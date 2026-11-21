#pragma once

#include "esphome/core/defines.h"

#ifdef USE_ESP32

#include "esphome/components/media_source/media_source.h"
#include "esphome/core/component.h"

#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

#include <atomic>
#include <string>

namespace esphome::sd_audio {

/// Plays MP3 files from the SD card. A FreeRTOS task reads the file in chunks, decodes it with
/// micro-mp3 and writes PCM to the orchestrator (the speaker_source media player).
class SdAudioMediaSource final : public Component, public media_source::MediaSource {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;

  void set_mount_point(const std::string &mount_point) { this->mount_point_ = mount_point; }

  // MediaSource interface
  bool play_uri(const std::string &uri) override;
  void handle_command(media_source::MediaSourceCommand command) override;
  bool can_handle(const std::string &uri) const override;

 protected:
  enum Result : uint8_t { RESULT_NONE, RESULT_FINISHED, RESULT_FAILED };

  static void task_entry_(void *arg);
  void run_();

  std::string mount_point_;
  std::string path_;
  TaskHandle_t task_{nullptr};

  // Shared between the main loop and the playback task.
  std::atomic<bool> running_{false};
  std::atomic<bool> stop_{false};
  std::atomic<bool> pause_{false};
  std::atomic<uint8_t> result_{RESULT_NONE};
};

}  // namespace esphome::sd_audio

#endif  // USE_ESP32
