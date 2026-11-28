document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const complaintActivitySelect = document.getElementById("complaint-activity");
  const signupForm = document.getElementById("signup-form");
  const complaintForm = document.getElementById("complaint-form");
  const complaintLoginForm = document.getElementById("login-form");
  const teacherLoginForm = document.getElementById("teacher-login-form");
  const complaintsList = document.getElementById("complaints-list");
  const accountInfo = document.getElementById("account-info");
  const accountButton = document.getElementById("account-button");
  const accountMenu = document.getElementById("account-menu");
  const loginButton = document.getElementById("login-button");
  const teacherLogoutButton = document.getElementById("teacher-logout-button");
  const accountLogoutButton = document.getElementById("account-logout-button");
  const loginDialog = document.getElementById("login-dialog");
  const loginError = document.getElementById("login-error");
  const teacherStatus = document.getElementById("teacher-status");
  const messageDiv = document.getElementById("message");
  let currentUser = null;
  let authorization = null;
  let teacherAuthorization = null;

  function showMessage(message, type) {
    messageDiv.textContent = message;
    messageDiv.className = type;
    setTimeout(() => messageDiv.classList.add("hidden"), 5000);
  }

  function authorizationHeader(username, password) {
    const bytes = new TextEncoder().encode(`${username}:${password}`);
    const binary = Array.from(bytes, (byte) => String.fromCharCode(byte)).join("");
    return `Basic ${btoa(binary)}`;
  }

  function updateTeacherControls(user = null) {
    const isStaff = user && ["staff", "admin"].includes(user.role);
    signupForm.classList.toggle("hidden", !isStaff);
    teacherLogoutButton.classList.toggle("hidden", !isStaff);
    loginButton.classList.toggle("hidden", Boolean(isStaff));
    teacherStatus.textContent = isStaff
      ? `Signed in as ${user.username || user.email}.`
      : "Sign in as staff to manage registrations.";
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

  function updateAccountSession(user, authHeader) {
    currentUser = user;
    authorization = authHeader;
    accountInfo.classList.remove("hidden");
    complaintLoginForm.classList.add("hidden");
    document.getElementById("signed-in-user").textContent =
      `Signed in as ${user.email} (${user.role})`;
    complaintForm.classList.toggle("hidden", user.role !== "student");
    complaintsList.replaceChildren();
    fetchComplaints();
  }

  async function login(username, password) {
    const authHeader = authorizationHeader(username, password);
    const response = await fetch("/auth/login", {
      method: "POST",
      headers: { Authorization: authHeader },
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Sign in failed.");
    return { result, authHeader };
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
          addText(
            thread,
            "p",
            `${reply.author} · ${new Date(reply.created_at).toLocaleString()}`
          );
          addText(thread, "blockquote", reply.message);
        });
        card.appendChild(thread);

        if (["staff", "admin"].includes(currentUser.role)) {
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

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();
      activitiesList.replaceChildren();
      activitySelect.replaceChildren(new Option("-- Select an activity --", ""));
      complaintActivitySelect.replaceChildren(new Option("-- No activity --", ""));

      Object.entries(activities).forEach(([name, details]) => {
        const card = document.createElement("div");
        card.className = "activity-card";
        addText(card, "h4", name);
        addText(card, "p", details.description);
        addText(card, "p", `Schedule: ${details.schedule}`);
        addText(
          card,
          "p",
          `Availability: ${details.max_participants - details.participants.length} spots left`
        );

        const participants = document.createElement("div");
        participants.className = "participants-container";
        if (details.participants.length) {
          addText(participants, "h5", "Participants:");
          const list = document.createElement("ul");
          list.className = "participants-list";
          details.participants.forEach((email) => {
            const item = document.createElement("li");
            addText(item, "span", email, "participant-email");
            if (teacherAuthorization) {
              const remove = document.createElement("button");
              remove.className = "delete-btn";
              remove.type = "button";
              remove.textContent = "Remove";
              remove.setAttribute("aria-label", `Unregister ${email}`);
              remove.addEventListener("click", () => handleUnregister(name, email));
              item.appendChild(remove);
            }
            list.appendChild(item);
          });
          participants.appendChild(list);
        } else {
          addText(participants, "p", "No participants yet");
        }
        card.appendChild(participants);
        activitiesList.appendChild(card);

        [activitySelect, complaintActivitySelect].forEach((select) => {
          const option = new Option(name, name);
          select.appendChild(option);
        });
      });
      fetchComplaints();
    } catch (error) {
      activitiesList.replaceChildren();
      addText(activitiesList, "p", "Failed to load activities. Please try again later.");
      console.error("Error fetching activities:", error);
    }
  }

  async function handleUnregister(activity, email) {
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/unregister?email=${encodeURIComponent(email)}`,
        { method: "DELETE", headers: { Authorization: teacherAuthorization } }
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to unregister.");
      showMessage(result.message, "success");
      fetchActivities();
    } catch (error) {
      showMessage(error.message || "Failed to unregister. Please try again.", "error");
    }
  }

  accountButton.addEventListener("click", () => {
    const expanded = accountButton.getAttribute("aria-expanded") === "true";
    accountButton.setAttribute("aria-expanded", String(!expanded));
    accountMenu.classList.toggle("hidden", expanded);
  });

  loginButton.addEventListener("click", () => {
    accountMenu.classList.add("hidden");
    accountButton.setAttribute("aria-expanded", "false");
    loginDialog.showModal();
  });

  document.getElementById("cancel-login").addEventListener("click", () => {
    teacherLoginForm.reset();
    loginError.className = "hidden";
    loginError.textContent = "";
    loginDialog.close();
  });

  teacherLoginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    loginError.className = "hidden";
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;
    try {
      const { result, authHeader } = await login(username, password);
      if (!["staff", "admin"].includes(result.role)) {
        throw new Error("Staff access required.");
      }
      teacherAuthorization = authHeader;
      updateTeacherControls(result);
      updateAccountSession(result, authHeader);
      teacherLoginForm.reset();
      loginDialog.close();
      fetchActivities();
      showMessage(`Signed in as ${result.username || result.email}.`, "success");
    } catch (error) {
      loginError.textContent = error.message || "Unable to log in.";
      loginError.className = "error";
      document.getElementById("password").value = "";
    }
  });

  complaintLoginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;
    try {
      const { result, authHeader } = await login(email, password);
      authorization = authHeader;
      teacherAuthorization = ["staff", "admin"].includes(result.role)
        ? authHeader
        : null;
      updateTeacherControls(result);
      updateAccountSession(result, authHeader);
      fetchActivities();
    } catch (error) {
      showMessage(error.message || "Sign in failed.", "error");
    }
  });

  function logout() {
    currentUser = null;
    authorization = null;
    teacherAuthorization = null;
    complaintLoginForm.reset();
    teacherLoginForm.reset();
    complaintLoginForm.classList.remove("hidden");
    accountInfo.classList.add("hidden");
    complaintForm.classList.add("hidden");
    complaintsList.replaceChildren();
    addText(complaintsList, "p", "Sign in to view complaint threads.");
    updateTeacherControls();
    accountMenu.classList.add("hidden");
    accountButton.setAttribute("aria-expanded", "false");
    fetchActivities();
  }

  teacherLogoutButton.addEventListener("click", logout);
  accountLogoutButton.addEventListener("click", logout);

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("email").value;
    const activity = activitySelect.value;
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/signup?email=${encodeURIComponent(email)}`,
        { method: "POST", headers: { Authorization: teacherAuthorization } }
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to sign up.");
      showMessage(result.message, "success");
      signupForm.reset();
      fetchActivities();
    } catch (error) {
      showMessage(error.message || "Failed to sign up. Please try again.", "error");
    }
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

  updateTeacherControls();
  fetchActivities();
});
