document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const messageDiv = document.getElementById("message");
  const staffLoginToggle = document.getElementById("staff-login-toggle");
  const staffLoginForm = document.getElementById("staff-login-form");
  const staffLogout = document.getElementById("staff-logout");
  const staffMessage = document.getElementById("staff-message");
  const attendanceResult = document.getElementById("attendance-result");
  let isStaff = false;

  function showMessage(element, message, className = "info") {
    element.textContent = message;
    element.className = className;
    element.classList.remove("hidden");
  }

  function setStaffMode(enabled) {
    isStaff = enabled;
    staffLoginToggle.classList.toggle("hidden", enabled);
    staffLoginForm.classList.add("hidden");
    staffLogout.classList.toggle("hidden", !enabled);
  }

  function createTextElement(tagName, text, className) {
    const element = document.createElement(tagName);
    element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) throw new Error("Failed to load activities");
      const activities = await response.json();

      activitiesList.replaceChildren();
      activitySelect.replaceChildren(new Option("-- Select an activity --", ""));
      const staffAttendanceRequests = [];

      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";
        activityCard.append(
          createTextElement("h4", name),
          createTextElement("p", details.description),
          createTextElement("p", `Schedule: ${details.schedule}`),
          createTextElement(
            "p",
            `Availability: ${details.max_participants - details.participants.length} spots left`
          )
        );

        const participantsContainer = document.createElement("div");
        participantsContainer.className = "participants-container";
        const participantsSection = document.createElement("div");
        participantsSection.className = "participants-section";
        participantsSection.appendChild(createTextElement("h5", "Participants:"));
        if (details.participants.length) {
          const participantsList = document.createElement("ul");
          participantsList.className = "participants-list";
          details.participants.forEach((email) => {
            const item = document.createElement("li");
            item.appendChild(createTextElement("span", email, "participant-email"));
            const unregisterButton = createTextElement("button", "❌", "delete-btn");
            unregisterButton.type = "button";
            unregisterButton.dataset.activity = name;
            unregisterButton.dataset.email = email;
            unregisterButton.setAttribute("aria-label", `Unregister ${email}`);
            unregisterButton.addEventListener("click", handleUnregister);
            item.appendChild(unregisterButton);
            participantsList.appendChild(item);
          });
          participantsSection.appendChild(participantsList);
        } else {
          participantsSection.appendChild(createTextElement("p", "No participants yet"));
        }
        participantsContainer.appendChild(participantsSection);
        activityCard.appendChild(participantsContainer);
        activitiesList.appendChild(activityCard);

        activitySelect.add(new Option(name, name));
        if (isStaff) staffAttendanceRequests.push(loadStaffAttendance(name, activityCard));
      });

      await Promise.all(staffAttendanceRequests);
    } catch (error) {
      activitiesList.replaceChildren(
        createTextElement("p", "Failed to load activities. Please try again later.")
      );
      console.error("Error fetching activities:", error);
    }
  }

  async function loadStaffAttendance(activity, card) {
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/attendance`
      );
      if (!response.ok) throw new Error("Could not load attendance");
      const data = await response.json();
      let section = card.querySelector(".attendance-section");
      if (!section) {
        section = document.createElement("div");
        section.className = "attendance-section";
        card.appendChild(section);
      }
      section.replaceChildren(
        createTextElement(
          "p",
          `Attendance: ${data.summary.present} present, ${data.summary.absent} absent, ${data.summary.not_recorded} not recorded`,
          "attendance-summary"
        )
      );
      const list = document.createElement("ul");
      list.className = "attendance-list";
      data.participants.forEach(({ email, status }) => {
        const item = document.createElement("li");
        item.appendChild(createTextElement("span", email, "participant-email"));
        item.appendChild(
          createTextElement("span", status || "Not recorded", "attendance-status")
        );
        ["present", "absent"].forEach((value) => {
          const button = createTextElement(
            "button",
            value === "present" ? "Present" : "Absent",
            `attendance-button ${value}`
          );
          button.type = "button";
          button.addEventListener("click", () =>
            updateAttendance(activity, email, value, card)
          );
          item.appendChild(button);
        });
        list.appendChild(item);
      });
      section.appendChild(list);
    } catch (error) {
      showMessage(staffMessage, error.message, "error");
    }
  }

  async function updateAttendance(activity, email, status, card) {
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/attendance`,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, status }),
        }
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not update attendance");
      await loadStaffAttendance(activity, card);
      showMessage(staffMessage, result.message, "success");
    } catch (error) {
      showMessage(staffMessage, error.message, "error");
    }
  }

  async function handleUnregister(event) {
    const { activity, email } = event.currentTarget.dataset;
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/unregister?email=${encodeURIComponent(email)}`,
        { method: "DELETE" }
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "An error occurred");
      showMessage(messageDiv, result.message, "success");
      await fetchActivities();
    } catch (error) {
      showMessage(messageDiv, error.message, "error");
    }
  }

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("email").value;
    const activity = activitySelect.value;
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/signup?email=${encodeURIComponent(email)}`,
        { method: "POST" }
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "An error occurred");
      showMessage(messageDiv, result.message, "success");
      signupForm.reset();
      await fetchActivities();
    } catch (error) {
      showMessage(messageDiv, error.message, "error");
    }
  });

  document.getElementById("attendance-check").addEventListener("click", async () => {
    const email = document.getElementById("email").value;
    const activity = activitySelect.value;
    if (!email || !activity) {
      showMessage(attendanceResult, "Enter your email and select an activity.", "error");
      return;
    }
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/attendance/me?email=${encodeURIComponent(email)}`
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not load attendance");
      showMessage(
        attendanceResult,
        `Your attendance: ${result.status || "Not recorded yet"}`,
        "info"
      );
    } catch (error) {
      showMessage(attendanceResult, error.message, "error");
    }
  });

  staffLoginToggle.addEventListener("click", () => {
    staffLoginForm.classList.toggle("hidden");
  });

  staffLoginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const response = await fetch("/staff/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: document.getElementById("staff-username").value,
          password: document.getElementById("staff-password").value,
        }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Staff login failed");
      staffLoginForm.reset();
      setStaffMode(true);
      showMessage(staffMessage, result.message, "success");
      await fetchActivities();
    } catch (error) {
      showMessage(staffMessage, error.message, "error");
    }
  });

  staffLogout.addEventListener("click", async () => {
    try {
      const response = await fetch("/staff/logout", { method: "POST" });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Staff logout failed");
      setStaffMode(false);
      showMessage(staffMessage, result.message, "success");
      await fetchActivities();
    } catch (error) {
      showMessage(staffMessage, error.message, "error");
    }
  });

  fetch("/staff/session")
    .then((response) => response.json())
    .then((result) => {
      if (result.authenticated) setStaffMode(true);
    })
    .catch((error) => console.error("Error checking staff session:", error))
    .finally(fetchActivities);
});
