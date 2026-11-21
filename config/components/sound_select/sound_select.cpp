#include "sound_select.h"

#include <dirent.h>
#include <strings.h>

#include <algorithm>
#include <cctype>

#include "esphome/core/application.h"
#include "esphome/core/log.h"

namespace esphome::sound_select {

static const char *const TAG = "sound_select";

static bool has_mp3_extension(const std::string &name) {
  return name.size() > 4 && strcasecmp(name.c_str() + name.size() - 4, ".mp3") == 0;
}

std::string SoundSelect::option_for(const std::string &file_name) {
  std::string option = file_name.substr(0, file_name.rfind('.'));
  std::replace(option.begin(), option.end(), '_', ' ');
  if (!option.empty())
    option[0] = (char) toupper((unsigned char) option[0]);
  return option;
}

void SoundSelect::setup() {
  this->scan_();
  // Nothing plays after boot (phase 6): start on the none option.
  this->publish_state((size_t) 0);
}

void SoundSelect::loop() {
  if (this->rescan_requested_.exchange(false)) {
    if (this->scan_() && this->reboot_on_change_) {
      ESP_LOGI(TAG, "Sound list changed; restarting when nothing plays, so Home Assistant sees the new options");
      this->reboot_pending_ = true;
    }
  }
  // The none option is active whenever nothing plays (the YAML resets it when playback ends).
  if (this->reboot_pending_ && this->active_index().value_or(0) == 0) {
    ESP_LOGI(TAG, "Restarting for the new sound list");
    this->reboot_pending_ = false;
    App.safe_reboot();
  }
}

bool SoundSelect::scan_() {
  std::vector<std::pair<std::string, std::string>> found;  // option, file
  DIR *dir = opendir(this->path_.c_str());
  if (dir == nullptr) {
    ESP_LOGW(TAG, "Cannot open %s; is the card mounted?", this->path_.c_str());
  } else {
    while (struct dirent *entry = readdir(dir)) {
      std::string name(entry->d_name);
      if (entry->d_type == DT_DIR || name.empty() || name[0] == '.' || !has_mp3_extension(name))
        continue;
      found.emplace_back(option_for(name), name);
    }
    closedir(dir);
  }
  std::sort(found.begin(), found.end(),
            [](const auto &a, const auto &b) { return strcasecmp(a.first.c_str(), b.first.c_str()) < 0; });

  auto labels = std::make_unique<std::vector<std::string>>();
  std::vector<std::string> files;
  labels->push_back(this->none_option_);
  for (auto &item : found) {
    if (item.first.empty() || std::find(labels->begin(), labels->end(), item.first) != labels->end()) {
      ESP_LOGW(TAG, "Skipping '%s': its option '%s' is empty or already taken", item.second.c_str(),
               item.first.c_str());
      continue;
    }
    labels->push_back(item.first);
    files.push_back(item.second);
  }

  bool changed = this->labels_ == nullptr || *labels != *this->labels_;
  if (!changed)
    return false;

  // Keep the selected sound if it is still on the card; otherwise fall back to the none option.
  std::string current = this->has_state() ? std::string(this->current_option().c_str()) : this->none_option_;
  std::vector<const char *> pointers;
  for (auto &label : *labels)
    pointers.push_back(label.c_str());
  FixedVector<const char *> options;
  options.init(pointers.size());
  for (auto *p : pointers)
    options.push_back(p);
  this->traits.set_options(options);
  bool first_scan = this->labels_ == nullptr;
  this->labels_ = std::move(labels);
  this->files_ = std::move(files);

  ESP_LOGI(TAG, "%u sound(s) in %s", (unsigned) this->files_.size(), this->path_.c_str());
  for (size_t i = 0; i < this->files_.size(); i++)
    ESP_LOGD(TAG, "  '%s' <- %s", (*this->labels_)[i + 1].c_str(), this->files_[i].c_str());

  if (!first_scan) {
    auto index = this->index_of(current);
    if (index.has_value()) {
      // Same sound, maybe at a new index: update quietly, so on_value does not restart it.
      this->active_index_ = *index;
    } else {
      this->publish_state((size_t) 0);  // the playing sound was deleted: stop
    }
  }
  return !first_scan;
}

void SoundSelect::control(size_t index) { this->publish_state(index); }

std::string SoundSelect::file_at(size_t index) const {
  if (index == 0 || index > this->files_.size())
    return "";
  return this->files_[index - 1];
}

std::string SoundSelect::media_path_at(size_t index) const {
  std::string file = this->file_at(index);
  if (file.empty())
    return "";
  // The player's paths are relative to the card root (/sdcard).
  std::string folder = this->path_.size() > 7 ? this->path_.substr(7) : "";  // strip "/sdcard"
  if (!folder.empty() && folder.back() != '/')
    folder += '/';
  if (!folder.empty() && folder[0] == '/')
    folder.erase(0, 1);
  return folder + file;
}

void SoundSelect::dump_config() {
  LOG_SELECT("", "Sound select", this);
  ESP_LOGCONFIG(TAG,
                "  Folder: %s\n"
                "  Sounds: %u\n"
                "  Restart on change: %s",
                this->path_.c_str(), (unsigned) this->files_.size(), YESNO(this->reboot_on_change_));
}

}  // namespace esphome::sound_select
