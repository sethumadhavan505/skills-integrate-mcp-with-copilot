document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const resultActivitySelect = document.getElementById("result-activity");
  const signupForm = document.getElementById("signup-form");
  const messageDiv = document.getElementById("message");
  const staffMessage = document.getElementById("staff-message");
  let staffToken = null;

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";
      activitySelect.innerHTML = '<option value="">-- Select an activity --</option>';
      resultActivitySelect.innerHTML = '<option value="">-- Select an activity --</option>';

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft =
          details.max_participants - details.participants.length;
        const heading = document.createElement("h4");
        heading.textContent = name;
        const description = document.createElement("p");
        description.textContent = details.description;
        const schedule = document.createElement("p");
        schedule.innerHTML = "<strong>Schedule:</strong> ";
        schedule.append(document.createTextNode(details.schedule));
        const availability = document.createElement("p");
        availability.innerHTML = "<strong>Availability:</strong> ";
        availability.append(document.createTextNode(`${spotsLeft} spots left`));
        const participantsContainer = document.createElement("div");
        participantsContainer.className = "participants-container";
        const participantsSection = document.createElement("div");
        participantsSection.className = "participants-section";
        const participantsHeading = document.createElement("h5");
        participantsHeading.textContent = "Participants:";
        participantsSection.appendChild(participantsHeading);
        if (details.participants.length) {
          const participantsList = document.createElement("ul");
          participantsList.className = "participants-list";
          details.participants.forEach((email) => {
            const item = document.createElement("li");
            const address = document.createElement("span");
            address.className = "participant-email";
            address.textContent = email;
            const removeButton = document.createElement("button");
            removeButton.className = "delete-btn";
            removeButton.dataset.activity = name;
            removeButton.dataset.email = email;
            removeButton.textContent = "❌";
            removeButton.setAttribute("aria-label", `Unregister ${email}`);
            removeButton.addEventListener("click", handleUnregister);
            item.append(address, removeButton);
            participantsList.appendChild(item);
          });
          participantsSection.appendChild(participantsList);
        } else {
          const empty = document.createElement("p");
          empty.textContent = "No participants yet";
          participantsSection.appendChild(empty);
        }
        participantsContainer.appendChild(participantsSection);
        activityCard.append(
          heading,
          description,
          schedule,
          availability,
          participantsContainer
        );

        activitiesList.appendChild(activityCard);

        [activitySelect, resultActivitySelect].forEach((select) => {
          const option = document.createElement("option");
          option.value = name;
          option.textContent = name;
          select.appendChild(option);
        });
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

  function displayMessage(element, message, isError = false) {
    element.textContent = message;
    element.className = isError ? "error" : "success";
    element.classList.remove("hidden");
  }

  async function loadRankings() {
    const list = document.getElementById("rankings-list");
    try {
      const response = await fetch("/rankings");
      const rankings = await response.json();
      list.replaceChildren();
      rankings.forEach((entry) => {
        const item = document.createElement("li");
        item.textContent = `${entry.email}: ${entry.points} points`;
        list.appendChild(item);
      });
      if (!rankings.length) {
        list.innerHTML = "<li>No results have been published yet.</li>";
      }
    } catch (error) {
      list.innerHTML = "<li>Unable to load rankings.</li>";
    }
  }

  document.getElementById("dashboard-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("dashboard-email").value;
    const content = document.getElementById("dashboard-content");
    try {
      const response = await fetch(`/students/${encodeURIComponent(email)}/dashboard`);
      const dashboard = await response.json();
      if (!response.ok) throw new Error(dashboard.detail || "Unable to load dashboard");

      const summary = document.createElement("p");
      summary.textContent = `Points: ${dashboard.points} · Rank: ${
        dashboard.rank ?? "Unranked"
      }`;
      const participationHeading = document.createElement("h4");
      participationHeading.textContent = "Recent participation";
      const participationList = document.createElement("ul");
      dashboard.recent_participation.forEach((entry) => {
        const item = document.createElement("li");
        const date = entry.recorded_at
          ? ` (${new Date(entry.recorded_at).toLocaleDateString()})`
          : "";
        item.textContent = `${entry.activity}${date}`;
        participationList.appendChild(item);
      });
      if (!dashboard.recent_participation.length) {
        const item = document.createElement("li");
        item.textContent = "No current activity registrations.";
        participationList.appendChild(item);
      }

      const resultsHeading = document.createElement("h4");
      resultsHeading.textContent = "Recent results";
      const resultsList = document.createElement("ul");
      dashboard.recent_results.forEach((result) => {
        const item = document.createElement("li");
        item.textContent = `${result.activity}: ${result.summary} — ${result.place}, ${result.points} points`;
        if (result.attachment_url) {
          const link = document.createElement("a");
          link.href = result.attachment_url;
          link.textContent = " View attachment";
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          item.appendChild(link);
        }
        resultsList.appendChild(item);
      });
      if (!dashboard.recent_results.length) {
        const item = document.createElement("li");
        item.textContent = "No results have been published for this student.";
        resultsList.appendChild(item);
      }
      content.replaceChildren(
        summary,
        participationHeading,
        participationList,
        resultsHeading,
        resultsList
      );
    } catch (error) {
      content.textContent = error.message || "Unable to load dashboard.";
    }
  });

  document.getElementById("staff-login-form").addEventListener("submit", async (event) => {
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
      staffToken = result.access_token;
      document.getElementById("staff-panel").classList.remove("hidden");
      document.getElementById("staff-login-form").classList.add("hidden");
      displayMessage(staffMessage, "Staff login successful.");
      const rulesResponse = await fetch("/points/config");
      const rules = await rulesResponse.json();
      Object.entries(rules).forEach(([place, points]) => {
        document.getElementById(`points-${place}`).value = points;
      });
    } catch (error) {
      displayMessage(staffMessage, error.message || "Staff login failed.", true);
    }
  });

  document.getElementById("result-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const fieldEmails = (id) =>
      document
        .getElementById(id)
        .value.split(",")
        .map((email) => email.trim())
        .filter(Boolean);
    const result = {
      summary: document.getElementById("result-summary").value,
      attachment_url: document.getElementById("result-attachment").value || null,
      first_place: fieldEmails("first-place"),
      second_place: fieldEmails("second-place"),
      third_place: fieldEmails("third-place"),
      participation: fieldEmails("participation"),
    };
    try {
      const activity = document.getElementById("result-activity").value;
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/results`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: "Bearer " + staffToken,
          },
          body: JSON.stringify(result),
        }
      );
      const responseBody = await response.json();
      if (!response.ok) throw new Error(responseBody.detail || "Could not publish result");
      displayMessage(staffMessage, "Activity result published.");
      event.target.reset();
      await loadRankings();
    } catch (error) {
      displayMessage(staffMessage, error.message || "Could not publish result.", true);
    }
  });

  document.getElementById("points-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const rules = Object.fromEntries(
      ["first", "second", "third", "participation"].map((place) => [
        place,
        Number(document.getElementById(`points-${place}`).value),
      ])
    );
    try {
      const response = await fetch("/points/config", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + staffToken,
        },
        body: JSON.stringify(rules),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not save point values");
      displayMessage(staffMessage, "Point values saved for future results.");
    } catch (error) {
      displayMessage(staffMessage, error.message || "Could not save point values.", true);
    }
  });

  document.getElementById("reports-button").addEventListener("click", async () => {
    const output = document.getElementById("reports-output");
    try {
      const headers = { Authorization: "Bearer " + staffToken };
      const [resultsResponse, pointsResponse] = await Promise.all([
        fetch("/reports/results", { headers }),
        fetch("/reports/points", { headers }),
      ]);
      const [results, points] = await Promise.all([
        resultsResponse.json(),
        pointsResponse.json(),
      ]);
      if (!resultsResponse.ok || !pointsResponse.ok) {
        throw new Error("Unable to load staff reports");
      }
      output.textContent = JSON.stringify({ results, points }, null, 2);
    } catch (error) {
      output.textContent = error.message || "Unable to load staff reports.";
    }
  });

  document.getElementById("staff-logout").addEventListener("click", async () => {
    try {
      await fetch("/staff/logout", {
        method: "POST",
        headers: { Authorization: "Bearer " + staffToken },
      });
    } catch (error) {
      displayMessage(staffMessage, "Could not revoke the staff session.", true);
    } finally {
      staffToken = null;
      document.getElementById("staff-panel").classList.add("hidden");
      document.getElementById("staff-login-form").classList.remove("hidden");
      document.getElementById("reports-output").textContent = "";
      document.getElementById("staff-password").value = "";
    }
  });

  // Initialize app
  fetchActivities();
  loadRankings();
});
