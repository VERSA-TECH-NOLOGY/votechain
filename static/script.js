
// ========================================
// VOTECHAIN JAVASCRIPT
// Mobile navigation and user interactions
// ========================================


// Get the mobile navigation button.
const menuToggle = document.getElementById("menuToggle");


// Get the navigation links container.
const navLinks = document.getElementById("navLinks");


// Open and close the mobile navigation.
if (menuToggle && navLinks) {

    menuToggle.addEventListener("click", function () {

        navLinks.classList.toggle("active");

        // Change the menu icon when opened.
        if (navLinks.classList.contains("active")) {

            menuToggle.textContent = "✕";

        } else {

            menuToggle.textContent = "☰";

        }

    });

}


// Close the mobile navigation after clicking a link.
if (navLinks) {

    navLinks.querySelectorAll("a").forEach(function (link) {

        link.addEventListener("click", function () {

            navLinks.classList.remove("active");

            if (menuToggle) {
                menuToggle.textContent = "☰";
            }

        });

    });

}


// Ask for confirmation before submitting a ballot.
const ballotForm = document.getElementById("ballotForm");

if (ballotForm) {

    ballotForm.addEventListener("submit", function (event) {

        const selectedCandidate = document.querySelector(
            'input[name="candidate"]:checked'
        );

        if (!selectedCandidate) {

            event.preventDefault();

            alert("Please select a candidate first.");

            return;

        }

        const confirmed = confirm(
            "Are you sure you want to submit your demonstration vote? You cannot vote again using this account."
        );

        if (!confirmed) {

            event.preventDefault();

        }

    });

}
