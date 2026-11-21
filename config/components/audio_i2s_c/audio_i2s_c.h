#pragma once

#include "esphome/core/component.h"
#include "esphome/core/helpers.h"

#include <cstdint>
#include <string>

class Audio;

namespace esphome::audio_i2s_c {

/// Phase 3 path C test: ESP32-audioI2S plays files from the SD card (SD_MMC, 1-bit).
class AudioI2SC : public Component {
 public:
  void set_pins(uint8_t bclk, uint8_t lrclk, uint8_t dout, uint8_t sd_clk, uint8_t sd_cmd, uint8_t sd_d0,
                uint8_t sd_d3) {
    this->bclk_ = bclk;
    this->lrclk_ = lrclk;
    this->dout_ = dout;
    this->sd_clk_ = sd_clk;
    this->sd_cmd_ = sd_cmd;
    this->sd_d0_ = sd_d0;
    this->sd_d3_ = sd_d3;
  }

  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA; }

  /// Plays a file from the card root, e.g. "Sailor Vee.mp3".
  bool play(const std::string &file);
  void stop();
  /// 0-30, like the Volume number.
  void set_volume(uint8_t volume);
  bool is_playing() const;

 protected:
  Audio *audio_{nullptr};
  bool sd_ok_{false};
  uint8_t volume_{15};
  uint32_t last_stats_ms_{0};
  HighFrequencyLoopRequester high_freq_;
  uint8_t bclk_{0}, lrclk_{0}, dout_{0}, sd_clk_{0}, sd_cmd_{0}, sd_d0_{0}, sd_d3_{0};
};

}  // namespace esphome::audio_i2s_c
