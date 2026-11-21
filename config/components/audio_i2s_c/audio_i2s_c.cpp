#include "audio_i2s_c.h"

#include "esphome/core/hal.h"
#include "esphome/core/log.h"

#include <Arduino.h>
#include <Audio.h>
#include <SD_MMC.h>

namespace esphome::audio_i2s_c {

static const char *const TAG = "audio_i2s_c";
static const uint8_t VOLUME_STEPS = 30;

void AudioI2SC::setup() {
  // DAT3 high selects SD mode on the card (1-bit SDMMC leaves it unused otherwise).
  pinMode(this->sd_d3_, OUTPUT);
  digitalWrite(this->sd_d3_, HIGH);

  if (!SD_MMC.setPins(this->sd_clk_, this->sd_cmd_, this->sd_d0_)) {
    ESP_LOGE(TAG, "SD_MMC.setPins failed");
  }
  // Mount point, 1-bit mode, never format on failure.
  this->sd_ok_ = SD_MMC.begin("/sdcard", true, false);
  if (!this->sd_ok_) {
    ESP_LOGE(TAG, "SD card mount failed");
    this->status_set_warning();
  }

  Audio::audio_info_callback = [](Audio::msg_t m) {
    const char *event = static_cast<size_t>(m.e) < Audio::eventStr.size() ? Audio::eventStr[m.e] : "?";
    ESP_LOGD(TAG, "%s: %s", event, m.msg != nullptr ? m.msg : (m.s != nullptr ? m.s : ""));
  };

  this->audio_ = new Audio();  // NOLINT: lives for the whole runtime
  if (!this->audio_->setPinout(this->bclk_, this->lrclk_, this->dout_)) {
    ESP_LOGE(TAG, "I2S pinout failed");
    this->mark_failed();
    return;
  }
  this->audio_->setVolumeSteps(VOLUME_STEPS);
  // Same curve as the main firmware: 0-100 % maps linearly to -49..0 dB.
  this->audio_->setVolumeCurve([](float t) { return -49.0f + 49.0f * t; });
  this->set_volume(this->volume_);
}

void AudioI2SC::loop() {
  if (this->audio_ == nullptr)
    return;
  // Reads the file into the input buffer; decoding and I2S run in the library's own task.
  this->audio_->loop();

  if (!this->audio_->isRunning()) {
    this->high_freq_.stop();
    return;
  }
  this->high_freq_.start();
  const uint32_t now = millis();
  if (now - this->last_stats_ms_ >= 10000) {
    this->last_stats_ms_ = now;
    ESP_LOGD(TAG, "t=%us/%us, %u Hz, %u ch, %u b/s, buffer %u/%u, free heap %u, PSRAM %u",
             (unsigned) this->audio_->getAudioCurrentTime(), (unsigned) this->audio_->getAudioFileDuration(),
             (unsigned) this->audio_->getSampleRate(), (unsigned) this->audio_->getChannels(),
             (unsigned) this->audio_->getBitRate(), (unsigned) this->audio_->inBufferFilled(),
             (unsigned) this->audio_->getInBufferSize(), (unsigned) ESP.getFreeHeap(),
             (unsigned) ESP.getFreePsram());
  }
}

void AudioI2SC::dump_config() {
  ESP_LOGCONFIG(TAG, "ESP32-audioI2S (path C test)");
  ESP_LOGCONFIG(TAG, "  Library: %s", this->audio_ != nullptr ? this->audio_->getVersion() : "-");
  ESP_LOGCONFIG(TAG, "  SD card: %s", this->sd_ok_ ? "mounted" : "NOT mounted");
  if (this->sd_ok_)
    ESP_LOGCONFIG(TAG, "  SD size: %llu MB", SD_MMC.cardSize() / (1024ULL * 1024ULL));
}

bool AudioI2SC::play(const std::string &file) {
  if (this->audio_ == nullptr || !this->sd_ok_) {
    ESP_LOGE(TAG, "Cannot play: player or SD card not ready");
    return false;
  }
  std::string path = file.empty() || file[0] != '/' ? "/" + file : file;
  ESP_LOGI(TAG, "Playing %s", path.c_str());
  this->last_stats_ms_ = millis();
  bool ok = this->audio_->connecttoFS(SD_MMC, path.c_str());
  if (!ok)
    ESP_LOGE(TAG, "Could not open %s", path.c_str());
  return ok;
}

void AudioI2SC::stop() {
  if (this->audio_ == nullptr)
    return;
  ESP_LOGI(TAG, "Stop");
  this->audio_->stopSong();
}

void AudioI2SC::set_volume(uint8_t volume) {
  this->volume_ = volume > VOLUME_STEPS ? VOLUME_STEPS : volume;
  if (this->audio_ == nullptr)
    return;
  this->audio_->setMute(this->volume_ == 0);
  this->audio_->setVolume(this->volume_);
}

bool AudioI2SC::is_playing() const { return this->audio_ != nullptr && this->audio_->isRunning(); }

}  // namespace esphome::audio_i2s_c
