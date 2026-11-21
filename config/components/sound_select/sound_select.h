#pragma once

#include <atomic>
#include <memory>
#include <string>
#include <vector>

#include "esphome/components/select/select.h"
#include "esphome/core/component.h"

namespace esphome::sound_select {

/// Select "Sound": option 0 is the "none" option, the others come from the MP3 files on the card.
/// The YAML on_value automation plays file_at(i) or stops for i == 0.
class SoundSelect : public select::Select, public Component {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;
  // After the SD card has mounted.
  float get_setup_priority() const override { return setup_priority::LATE; }

  void set_path(const std::string &path) { this->path_ = path; }
  void set_none_option(const std::string &option) { this->none_option_ = option; }
  void set_reboot_on_change(bool reboot) { this->reboot_on_change_ = reboot; }

  /// Rescan the card (button "Rescan"). Safe to call from any task.
  void request_rescan() { this->rescan_requested_ = true; }
  /// File name (in the sound folder) for option index i; empty for the none option.
  std::string file_at(size_t index) const;
  /// Path for the player, e.g. "Thunder And Rain.mp3" (relative to the card root).
  std::string media_path_at(size_t index) const;

  /// Option text for a file name: "_" to space, no extension, first letter upper case (PROJECT.md decision 2).
  static std::string option_for(const std::string &file_name);

 protected:
  void control(size_t index) override;
  /// Returns true when the option list changed.
  bool scan_();

  std::string path_;
  std::string none_option_;
  bool reboot_on_change_{true};
  bool reboot_pending_{false};
  std::atomic<bool> rescan_requested_{false};

  // The select keeps pointers into labels_, so a new list is built in a new vector before the old one is freed.
  std::unique_ptr<std::vector<std::string>> labels_;
  std::vector<std::string> files_;  // files_[i - 1] belongs to option i
};

}  // namespace esphome::sound_select
