// Adds a link to the SD card file list (sd_file_server at /file) to the ESPHome web page.
(function () {
  function addLink() {
    if (document.getElementById("sd-files-link")) return;
    var a = document.createElement("a");
    a.id = "sd-files-link";
    a.href = "/file";
    a.textContent = "📁 SD card files";
    a.style.cssText =
      "position:fixed;bottom:16px;right:16px;z-index:1000;padding:6px 12px;border-radius:6px;" +
      "background:#03a9f4;color:#fff;font:14px sans-serif;text-decoration:none;";
    document.body.appendChild(a);
  }
  if (document.body) addLink();
  else document.addEventListener("DOMContentLoaded", addLink);
})();
