/* 3D Product Viewer — frontend logic
   No build step, no Node — plain JS + fetch + <model-viewer> via CDN. */

(function () {
  const turntable = document.getElementById("turntable");
  const fileInput = document.getElementById("fileInput");
  const titleInput = document.getElementById("titleInput");
  const generateBtn = document.getElementById("generateBtn");
  const statusBar = document.getElementById("statusBar");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  const downloads = document.getElementById("downloads");
  const errorText = document.getElementById("errorText");
  const viewerStage = document.getElementById("viewerStage");
  const viewerEmpty = document.getElementById("viewerEmpty");

  let selectedFile = null;
  let pollTimer = null;

  // ---------- Upload zone interactions ----------

  turntable.addEventListener("click", () => fileInput.click());

  turntable.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files && fileInput.files[0]) {
      setSelectedFile(fileInput.files[0]);
    }
  });

  ["dragenter", "dragover"].forEach((evt) => {
    turntable.addEventListener(evt, (e) => {
      e.preventDefault();
      turntable.classList.add("dragover");
    });
  });

  ["dragleave", "drop"].forEach((evt) => {
    turntable.addEventListener(evt, (e) => {
      e.preventDefault();
      turntable.classList.remove("dragover");
    });
  });

  turntable.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files && e.dataTransfer.files[0];
    if (file) setSelectedFile(file);
  });

  function setSelectedFile(file) {
    selectedFile = file;
    generateBtn.disabled = false;

    const reader = new FileReader();
    reader.onload = (e) => {
      let img = turntable.querySelector("img.preview");
      if (!img) {
        img = document.createElement("img");
        img.className = "preview";
        turntable.appendChild(img);
      }
      img.src = e.target.result;

      const label = turntable.querySelector(".turntable-label");
      if (label) label.style.display = "none";
    };
    reader.readAsDataURL(file);
  }

  // ---------- Submit / generate ----------

  generateBtn.addEventListener("click", async () => {
    if (!selectedFile) return;

    generateBtn.disabled = true;
    turntable.classList.add("spinning");
    resetResult();
    showStatus("pending", "Uploading photo\u2026");

    const formData = new FormData();
    formData.append("image", selectedFile);
    if (titleInput.value.trim()) {
      formData.append("title", titleInput.value.trim());
    }

    try {
      const res = await fetch("/api/upload/", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const errData = await safeJson(res);
        throw new Error(errData && errData.error ? errData.error : "Upload failed.");
      }

      const data = await res.json();
      showStatus(data.status, statusLabel(data.status));
      pollStatus(data.id);
    } catch (err) {
      turntable.classList.remove("spinning");
      generateBtn.disabled = false;
      showStatus("failed", "Upload failed");
      errorText.textContent = err.message || "Something went wrong.";
      errorText.style.display = "block";
    }
  });

  // ---------- Polling ----------

  function pollStatus(jobId) {
    if (pollTimer) clearInterval(pollTimer);

    pollTimer = setInterval(async () => {
      try {
        const res = await fetch(`/api/status/${jobId}/`);
        if (!res.ok) return;

        const data = await res.json();
        showStatus(data.status, statusLabel(data.status));

        if (data.status === "done") {
          clearInterval(pollTimer);
          turntable.classList.remove("spinning");
          generateBtn.disabled = false;
          renderModel(data);
        } else if (data.status === "failed") {
          clearInterval(pollTimer);
          turntable.classList.remove("spinning");
          generateBtn.disabled = false;
          errorText.textContent = data.error_message || "Reconstruction failed.";
          errorText.style.display = "block";
        }
      } catch (err) {
        // transient network error — keep polling
      }
    }, 3000);
  }

  // ---------- Result rendering ----------

  function renderModel(data) {
    viewerEmpty.style.display = "none";

    let mv = viewerStage.querySelector("model-viewer");
    if (!mv) {
      mv = document.createElement("model-viewer");
      mv.setAttribute("camera-controls", "");
      mv.setAttribute("auto-rotate", "");
      mv.setAttribute("shadow-intensity", "1");
      mv.setAttribute("exposure", "1");
      mv.setAttribute("min-camera-orbit", "auto 0deg auto");
      mv.setAttribute("max-camera-orbit", "auto 180deg auto");
      mv.setAttribute("interaction-prompt", "none");
      mv.style.background = "transparent";
      viewerStage.appendChild(mv);
    }
    mv.src = data.glb_url;

    downloads.innerHTML = "";
    if (data.glb_url) {
      downloads.appendChild(downloadLink(data.glb_url, "Download .GLB"));
    }
    if (data.obj_url) {
      downloads.appendChild(downloadLink(data.obj_url, "Download .OBJ"));
    }
  }

  function downloadLink(href, label) {
    const a = document.createElement("a");
    a.href = href;
    a.textContent = label;
    a.download = "";
    return a;
  }

  function resetResult() {
    errorText.style.display = "none";
    errorText.textContent = "";
    downloads.innerHTML = "";
    const mv = viewerStage.querySelector("model-viewer");
    if (mv) mv.remove();
    viewerEmpty.style.display = "block";
  }

  // ---------- Status UI helpers ----------

  function showStatus(status, label) {
    statusBar.style.display = "flex";
    statusDot.className = `status-dot ${status}`;
    statusText.textContent = label;
  }

  function statusLabel(status) {
    switch (status) {
      case "pending":
        return "Queued\u2026";
      case "processing":
        return "Reconstructing 3D model (this can take 30\u201390s on CPU)\u2026";
      case "done":
        return "Model ready";
      case "failed":
        return "Failed";
      default:
        return status;
    }
  }

  async function safeJson(res) {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }
})();