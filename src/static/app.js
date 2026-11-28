document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const messageDiv = document.getElementById("message");
  const certificateForm = document.getElementById("certificate-form");
  const certificateEmail = document.getElementById("certificate-email");
  const certificateActivity = document.getElementById("certificate-activity");
  const certificateMessage = document.getElementById("certificate-message");
  const certificatePreview = document.getElementById("certificate-preview");
  const certificateActions = document.getElementById("certificate-actions");

  function showCertificate(certificate) {
    document.getElementById("certificate-department").textContent =
      certificate.department;
    document.querySelector(".certificate-title").textContent =
      certificate.certificate_type;
    document.getElementById("certificate-student").textContent =
      certificate.student_name;
    document.getElementById("certificate-text").textContent =
      `${certificate.achievement_text} in ${certificate.activity}.`;
    document.getElementById("certificate-date").textContent =
      certificate.date;
    document.getElementById("certificate-staff").textContent =
      certificate.organizing_staff;
    certificatePreview.classList.remove("hidden");
    certificateActions.classList.remove("hidden");
  }

  certificateForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = certificateEmail.value.trim();
    const activity = certificateActivity.value;
    certificateMessage.className = "hidden";
    certificatePreview.classList.add("hidden");
    certificateActions.classList.add("hidden");

    try {
      const url = activity
        ? `/certificates/${encodeURIComponent(activity)}?email=${encodeURIComponent(email)}`
        : `/certificates?email=${encodeURIComponent(email)}`;
      const response = await fetch(url);
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Certificate not available");
      }

      if (activity) {
        showCertificate(data);
      } else if (Array.isArray(data) && data.length > 0) {
        certificateActivity.innerHTML =
          '<option value="">All available certificates</option>' +
          [...new Set(data.map((item) => item.activity))]
            .map((name) => `<option value="${name}">${name}</option>`)
            .join("");
        showCertificate(data[0]);
      } else {
        certificateMessage.textContent =
          "No published participation or result certificate is available.";
        certificateMessage.className = "error";
        certificateMessage.classList.remove("hidden");
      }
    } catch (error) {
      certificateMessage.textContent = error.message;
      certificateMessage.className = "error";
      certificateMessage.classList.remove("hidden");
    }
  });

  document.getElementById("print-certificate").addEventListener("click", () => {
    window.print();
  });

  document.getElementById("download-certificate").addEventListener("click", () => {
    const certificateHtml = `<!doctype html><html><head><meta charset="utf-8"><title>Certificate</title><style>@page{size:landscape;margin:0.5in}body{font-family:Arial,sans-serif;text-align:center;padding:10%}article{border:8px double #365314;padding:8%}</style></head><body><article>${certificatePreview.innerHTML}</article></body></html>`;
    const blob = new Blob([certificateHtml], { type: "text/html" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "mergington-certificate.html";
    link.click();
    URL.revokeObjectURL(link.href);
  });

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft =
          details.max_participants - details.participants.length;

        // Create participants HTML with delete icons instead of bullet points
        const participantsHTML =
          details.participants.length > 0
            ? `<div class="participants-section">
              <h5>Participants:</h5>
              <ul class="participants-list">
                ${details.participants
                  .map(
                    (email) =>
                      `<li><span class="participant-email">${email}</span><button class="delete-btn" data-activity="${name}" data-email="${email}">❌</button></li>`
                  )
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No participants yet</em></p>`;

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          <div class="participants-container">
            ${participantsHTML}
          </div>
        `;

        activitiesList.appendChild(activityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.target;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to unregister. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error unregistering:", error);
    }
  }

  // Handle form submission
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const activity = document.getElementById("activity").value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";
        signupForm.reset();

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to sign up. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error signing up:", error);
    }
  });

  // Initialize app
  fetchActivities();
});
