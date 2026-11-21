#include "sd_audio_media_source.h"

#ifdef USE_ESP32

#include "esphome/components/audio/audio.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

#include <micro_mp3/mp3_decoder.h>

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <memory>

namespace esphome::sd_audio {

static const char *const TAG = "sd_audio";

static constexpr char URI_PREFIX[] = "sd://";
static constexpr size_t URI_PREFIX_LEN = sizeof(URI_PREFIX) - 1;
// Large reads keep the SD card efficient; the buffer lives in PSRAM.
static constexpr size_t INPUT_BUFFER_SIZE = 32 * 1024;
static constexpr size_t REFILL_THRESHOLD = INPUT_BUFFER_SIZE / 2;
// Measured use is about 2.3 KB.
static constexpr size_t TASK_STACK_SIZE = 8192;
static constexpr uint32_t STATS_LOG_INTERVAL_MS = 10000;
static constexpr UBaseType_t TASK_PRIORITY = 2;
static constexpr uint32_t WRITE_TIMEOUT_MS = 50;
static constexpr uint32_t PAUSE_POLL_MS = 20;

// "Fire%20Cracking.mp3" -> "Fire Cracking.mp3", for URIs that arrive URL-encoded.
static std::string percent_decode(const char *in) {
  std::string out;
  for (size_t i = 0; in[i] != '\0'; i++) {
    if (in[i] == '%' && isxdigit((unsigned char) in[i + 1]) && isxdigit((unsigned char) in[i + 2])) {
      char hex[3] = {in[i + 1], in[i + 2], '\0'};
      out += static_cast<char>(strtol(hex, nullptr, 16));
      i += 2;
    } else {
      out += in[i];
    }
  }
  return out;
}

void SdAudioMediaSource::setup() { this->disable_loop(); }

void SdAudioMediaSource::dump_config() {
  ESP_LOGCONFIG(TAG,
                "SD Audio Media Source:\n"
                "  Mount point: %s",
                this->mount_point_.c_str());
}

bool SdAudioMediaSource::can_handle(const std::string &uri) const {
  return uri.compare(0, URI_PREFIX_LEN, URI_PREFIX) == 0;
}

bool SdAudioMediaSource::play_uri(const std::string &uri) {
  if (this->task_ != nullptr || !this->can_handle(uri)) {
    return false;
  }
  std::string name = percent_decode(uri.c_str() + URI_PREFIX_LEN);
  if (name.empty() || name.find("..") != std::string::npos) {
    ESP_LOGE(TAG, "Invalid file name in '%s'", uri.c_str());
    return false;
  }
  this->path_ = this->mount_point_ + (name[0] == '/' ? "" : "/") + name;

  this->stop_.store(false);
  this->pause_.store(false);
  this->result_.store(RESULT_NONE);
  this->running_.store(true);
  if (xTaskCreate(task_entry_, "sd_audio", TASK_STACK_SIZE, this, TASK_PRIORITY, &this->task_) != pdPASS) {
    ESP_LOGE(TAG, "Failed to start the playback task");
    this->running_.store(false);
    this->task_ = nullptr;
    return false;
  }
  ESP_LOGI(TAG, "Playing %s", this->path_.c_str());
  this->set_state_(media_source::MediaSourceState::PLAYING);
  this->enable_loop();
  return true;
}

void SdAudioMediaSource::handle_command(media_source::MediaSourceCommand command) {
  switch (command) {
    case media_source::MediaSourceCommand::STOP:
      this->stop_.store(true);
      this->pause_.store(false);
      break;
    case media_source::MediaSourceCommand::PAUSE:
      if (this->get_state() != media_source::MediaSourceState::PLAYING)
        break;
      this->pause_.store(true);
      this->set_state_(media_source::MediaSourceState::PAUSED);
      break;
    case media_source::MediaSourceCommand::PLAY:
      if (this->get_state() != media_source::MediaSourceState::PAUSED)
        break;
      this->pause_.store(false);
      this->set_state_(media_source::MediaSourceState::PLAYING);
      break;
    default:
      break;
  }
}

// The task ends by itself; the main loop reports the outcome.
void SdAudioMediaSource::loop() {
  if (this->task_ == nullptr || this->running_.load()) {
    return;
  }
  this->task_ = nullptr;
  if (this->result_.load() == RESULT_FAILED) {
    this->set_state_(media_source::MediaSourceState::ERROR);
  }
  this->set_state_(media_source::MediaSourceState::IDLE);
  this->disable_loop();
}

void SdAudioMediaSource::task_entry_(void *arg) {
  auto *self = static_cast<SdAudioMediaSource *>(arg);
  self->run_();
  self->running_.store(false);
  vTaskDelete(nullptr);
}

void SdAudioMediaSource::run_() {
  FILE *file = fopen(this->path_.c_str(), "rb");
  if (file == nullptr) {
    ESP_LOGE(TAG, "Cannot open %s", this->path_.c_str());
    this->result_.store(RESULT_FAILED);
    return;
  }

  RAMAllocator<uint8_t> allocator;
  uint8_t *input = allocator.allocate(INPUT_BUFFER_SIZE);
  uint8_t *output = allocator.allocate(micro_mp3::MP3_MIN_OUTPUT_BUFFER_BYTES);
  auto decoder = make_unique<micro_mp3::Mp3Decoder>();
  if (input == nullptr || output == nullptr || decoder == nullptr) {
    ESP_LOGE(TAG, "Out of memory");
    this->result_.store(RESULT_FAILED);
  }

  size_t length = 0;    // valid bytes in input
  size_t position = 0;  // next byte to decode
  bool eof = false;
  bool need_more = false;
  bool have_info = false;
  audio::AudioStreamInfo info;
  // Diagnostics, logged every STATS_LOG_INTERVAL_MS: at 44.1 kHz real time is 441000 frames per 10 s.
  uint32_t stats_start = millis();
  uint32_t frames_out = 0;
  uint32_t decode_errors = 0;
  uint32_t max_read_ms = 0;
  uint32_t max_decode_ms = 0;
  uint32_t max_write_ms = 0;

  while (this->result_.load() == RESULT_NONE && !this->stop_.load()) {
    // Refill: keep the unread tail and read the next chunk after it.
    if (!eof && (need_more || length - position < REFILL_THRESHOLD)) {
      if (position == 0 && length == INPUT_BUFFER_SIZE) {
        ESP_LOGE(TAG, "MP3 frame larger than the input buffer");
        this->result_.store(RESULT_FAILED);
        break;
      }
      memmove(input, input + position, length - position);
      length -= position;
      position = 0;
      uint32_t read_start = millis();
      size_t read = fread(input + length, 1, INPUT_BUFFER_SIZE - length, file);
      max_read_ms = std::max(max_read_ms, millis() - read_start);
      if (read == 0) {
        if (ferror(file)) {
          ESP_LOGE(TAG, "Read error in %s", this->path_.c_str());
          this->result_.store(RESULT_FAILED);
          break;
        }
        eof = true;
      }
      length += read;
      need_more = false;
    }
    if (position >= length && eof) {
      this->result_.store(RESULT_FINISHED);
      break;
    }

    size_t consumed = 0;
    size_t samples = 0;
    uint32_t decode_start = millis();
    micro_mp3::Mp3Result result = decoder->decode(input + position, length - position, output,
                                                  micro_mp3::MP3_MIN_OUTPUT_BUFFER_BYTES, consumed, samples);
    position += consumed;
    max_decode_ms = std::max(max_decode_ms, millis() - decode_start);

    if (result == micro_mp3::MP3_STREAM_INFO_READY || result == micro_mp3::MP3_STREAM_INFO_CHANGED) {
      info = audio::AudioStreamInfo(16, decoder->get_channels(), decoder->get_sample_rate());
      have_info = true;
      continue;
    }
    if (result == micro_mp3::MP3_NEED_MORE_DATA) {
      if (eof) {
        this->result_.store(RESULT_FINISHED);
        break;
      }
      need_more = true;
      continue;
    }
    if (result == micro_mp3::MP3_DECODE_ERROR) {
      decode_errors++;
      if (consumed == 0 && position < length) {
        position++;  // never spin on the same byte
      }
      continue;
    }
    if (result < 0) {
      ESP_LOGE(TAG, "Decoder error %d", static_cast<int>(result));
      this->result_.store(RESULT_FAILED);
      break;
    }
    if (samples == 0 || !have_info) {
      continue;
    }

    if (millis() - stats_start >= STATS_LOG_INTERVAL_MS) {
      ESP_LOGD(TAG, "%u ms: %u frames out (%u Hz, %u ch), %u decode errors, max read %u ms, decode %u ms, write %u ms, "
               "stack free %u",
               static_cast<unsigned>(millis() - stats_start), static_cast<unsigned>(frames_out),
               static_cast<unsigned>(info.get_sample_rate()), static_cast<unsigned>(info.get_channels()),
               static_cast<unsigned>(decode_errors), static_cast<unsigned>(max_read_ms),
               static_cast<unsigned>(max_decode_ms), static_cast<unsigned>(max_write_ms),
               static_cast<unsigned>(uxTaskGetStackHighWaterMark(nullptr)));
      stats_start = millis();
      frames_out = decode_errors = max_read_ms = max_decode_ms = max_write_ms = 0;
    }
    frames_out += samples;

    // Blocks while the speaker buffer is full; that paces the task.
    const uint8_t *pcm = output;
    size_t remaining = samples * info.get_channels() * sizeof(int16_t);
    while (remaining > 0 && !this->stop_.load()) {
      if (this->pause_.load()) {
        vTaskDelay(pdMS_TO_TICKS(PAUSE_POLL_MS));
        continue;
      }
      uint32_t write_start = millis();
      size_t written = this->write_output(pcm, remaining, WRITE_TIMEOUT_MS, info);
      max_write_ms = std::max(max_write_ms, millis() - write_start);
      pcm += written;
      remaining -= written;
    }
  }

  if (this->result_.load() == RESULT_NONE) {
    this->result_.store(RESULT_FINISHED);  // stopped
  }
  fclose(file);
  allocator.deallocate(input, INPUT_BUFFER_SIZE);
  allocator.deallocate(output, micro_mp3::MP3_MIN_OUTPUT_BUFFER_BYTES);
}

}  // namespace esphome::sd_audio

#endif  // USE_ESP32
