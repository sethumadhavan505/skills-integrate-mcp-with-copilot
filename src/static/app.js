document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const complaintActivitySelect = document.getElementById("complaint-activity");
  const signupForm = document.getElementById("signup-form");
  const messageDiv = document.getElementById("message");
  const loginForm = document.getElementById("login-form");
  const accountInfo = document.getElementById("account-info");
  const complaintForm = document.getElementById("complaint-form");
  const complaintsList = document.getElementById("complaints-list");
  let currentUser = null;
  let authorization = null;

  function showMessage(message, type) {
    messageDiv.textContent = message;
    messageDiv.className = type;
    messageDiv.classList.remove("hidden");
  }

  async function complaintRequest(url, options = {}) {
    return fetch(url, {
      ...options,
      headers: {
        Authorization: authorization,
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  }

  function addText(parent, tag, text, className) {
    const element = document.createElement(tag);
    element.textContent = text;
    if (className) element.className = className;
    parent.appendChild(element);
    return element;
  }

  async function fetchComplaints() {
    if (!currentUser) return;
    try {
      const response = await complaintRequest("/complaints");
      if (!response.ok) throw new Error("Unable to load complaint threads.");
      const complaints = await response.json();
      complaintsList.replaceChildren();
      if (complaints.length === 0) {
        addText(complaintsList, "p", "No complaints have been submitted.");
        return;
      }

      complaints.forEach((complaint) => {
        const card = document.createElement("article");
        card.className = "complaint-card";
        addText(card, "h4", complaint.subject);
        addText(card, "p", complaint.details);
        addText(
          card,
          "p",
          `Submitted by ${complaint.student} · ${new Date(complaint.created_at).toLocaleString()}`
        );
        if (complaint.activity) addText(card, "p", `Activity: ${complaint.activity}`);
        addText(card, "p", `Status: ${complaint.status}`, "complaint-status");

        if (complaint.attachment_name) {
          const download = document.createElement("button");
          download.type = "button";
          download.textContent = `Download ${complaint.attachment_name}`;
          download.addEventListener("click", async () => {
            try {
              const fileResponse = await complaintRequest(
                `/complaints/${complaint.id}/attachment`
              );
              if (!fileResponse.ok) throw new Error();
              const url = URL.createObjectURL(await fileResponse.blob());
              const link = document.createElement("a");
              link.href = url;
              link.download = complaint.attachment_name;
              link.click();
              URL.revokeObjectURL(url);
            } catch {
              showMessage("Unable to download this document.", "error");
            }
          });
          card.appendChild(download);
        }

        const thread = document.createElement("div");
        thread.className = "complaint-thread";
        addText(thread, "h5", "History");
        if (complaint.replies.length === 0) addText(thread, "p", "No replies yet.");
        complaint.replies.forEach((reply) => {
          addText(thread, "p", `${reply.author} · ${new Date(reply.created_at).toLocaleString()}`);
          addText(thread, "blockquote", reply.message);
        });
        card.appendChild(thread);

        if (currentUser.role === "staff" || currentUser.role === "admin") {
          const statusSelect = document.createElement("select");
          ["New", "Processing", "Resolved"].forEach((status) => {
            const option = document.createElement("option");
            option.value = status;
            option.textContent = status;
            option.selected = complaint.status === status;
            statusSelect.appendChild(option);
          });
          const updateButton = document.createElement("button");
          updateButton.type = "button";
          updateButton.textContent = "Update Status";
          updateButton.addEventListener("click", async () => {
            await complaintRequest(`/complaints/${complaint.id}`, {
              method: "PATCH",
              body: JSON.stringify({ status: statusSelect.value }),
            });
            fetchComplaints();
          });
          card.append(statusSelect, updateButton);

          const replyInput = document.createElement("textarea");
          replyInput.setAttribute("aria-label", "Staff reply");
          replyInput.maxLength = 5000;
          replyInput.placeholder = "Write a reply";
          const replyButton = document.createElement("button");
          replyButton.type = "button";
          replyButton.textContent = "Reply";
          replyButton.addEventListener("click", async () => {
            if (!replyInput.value.trim()) return;
            await complaintRequest(`/complaints/${complaint.id}/replies`, {
              method: "POST",
              body: JSON.stringify({ message: replyInput.value }),
            });
            fetchComplaints();
          });
          card.append(replyInput, replyButton);
        }
        complaintsList.appendChild(card);
      });
    } catch (error) {
      complaintsList.replaceChildren();
      addText(complaintsList, "p", error.message);
    }
  }

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";
      activitySelect.replaceChildren(new Option("-- Select an activity --", ""));
      complaintActivitySelect.replaceChildren(new Option("-- No activity --", ""));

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
        complaintActivitySelect.appendChild(option.cloneNode(true));
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
      fetchComplaints();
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

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;
    const credentials = btoa(`${email}:${password}`);
    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: { Authorization: `Basic ${credentials}` },
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Sign in failed.");
      authorization = `Basic ${credentials}`;
      currentUser = result;
      loginForm.classList.add("hidden");
      accountInfo.classList.remove("hidden");
      document.getElementById("signed-in-user").textContent =
        `Signed in as ${result.email} (${result.role})`;
      complaintForm.classList.toggle("hidden", result.role !== "student");
      fetchComplaints();
    } catch (error) {
      showMessage(error.message, "error");
    }
  });

  document.getElementById("logout-button").addEventListener("click", () => {
    currentUser = null;
    authorization = null;
    loginForm.reset();
    loginForm.classList.remove("hidden");
    accountInfo.classList.add("hidden");
    complaintForm.classList.add("hidden");
    complaintsList.replaceChildren();
    addText(complaintsList, "p", "Sign in to view complaint threads.");
  });

  complaintForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const file = document.getElementById("complaint-attachment").files[0];
    if (file && file.size > 5 * 1024 * 1024) {
      showMessage("Supporting documents must be 5 MB or smaller.", "error");
      return;
    }
    try {
      let attachmentData = {};
      if (file) {
        const dataUrl = await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result);
          reader.onerror = reject;
          reader.readAsDataURL(file);
        });
        attachmentData = {
          attachment_name: file.name,
          attachment_content_base64: dataUrl.split(",")[1],
        };
      }
      const response = await complaintRequest("/complaints", {
        method: "POST",
        body: JSON.stringify({
          subject: document.getElementById("complaint-subject").value,
          details: document.getElementById("complaint-details").value,
          activity: complaintActivitySelect.value || null,
          ...attachmentData,
        }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to submit complaint.");
      complaintForm.reset();
      showMessage("Complaint submitted.", "success");
      fetchComplaints();
    } catch (error) {
      showMessage(error.message || "Unable to submit complaint.", "error");
    }
  });

  // Initialize app
  fetchActivities();
});
