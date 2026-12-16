// =====================================
// CleanTrack - Authority Page
// =====================================

document.addEventListener("DOMContentLoaded", function () {

    const addressInput =
        document.getElementById("authority-address");

    const detectButton =
        document.getElementById("detect-authority-location");

    const searchButton =
        document.getElementById("search-authority-btn");

    const statusMessage =
        document.getElementById("authority-location-status");

    if (!addressInput || !detectButton ||
        !searchButton || !statusMessage) {

        console.error("Authority page elements were not found.");
        return;
    }

    let detectedLatitude = null;
    let detectedLongitude = null;

    // Show status messages
    function showStatus(message, isError = false) {

        statusMessage.textContent = message;

        statusMessage.style.color =
            isError ? "#c0392b" : "#236b43";
    }
    // =====================================
// CLEANTTRACK DEMO LOCATION DETAILS
// =====================================

function displayDemoDetails(type) {

    const locations = {

        maruti: {
            address: "Maruti Galli, Raviwar Peth, Belagavi, Karnataka - 590001, India",
            area: "Public Area",
            message: "Government civic services are available at this public location.",
            mla: "Asif (Raju) Sait",
            mp: "Jagadish Shettar"
        },

        college: {
            address: "KLE Society's College of BCA (RLSI), College Road, Kallehol, Camp, Belagavi, Karnataka - 590001, India",
            area: "Private / Institutional Area",
            message: "Government civic services are not available at this location because it is classified as a private institutional area.",
            mla: "Asif (Raju) Sait",
            mp: "Jagadish Shettar"
        }

    };

    const data = locations[type];

    addressInput.value = data.address;
    const allocatedArea =
    document.getElementById("authority-allocated-area");

    if (allocatedArea) {
    allocatedArea.textContent = "Belagavi City";
   }

    document.getElementById("mla-name").textContent = data.mla;
    document.getElementById("mp-name").textContent = data.mp;
   
    document.getElementById("authority-pincode").textContent = "590001";

    const department = document.getElementById("authority-department");
    const officer = document.getElementById("authority-officer");

    if (department) {
    department.textContent = "Municipal Corporation";
    
}

    if (officer) {
    officer.textContent = "Shri Kartik M(Head of Belagavi Corporation)";
    }

    showStatus(data.message, type === "college");
}
    // =====================================
    // SEARCH AUTHORITY
    // =====================================

    async function searchAuthority(address, useGPS = false) {

        address = address.trim();
        // Demo: Maruti Galli manual address
        if (address.toLowerCase().includes("maruti galli")) {
        displayDemoDetails("maruti");
        return;
        }
        if (!address) {

            showStatus(
                "Please enter an address or PIN code.",
                true
            );

            addressInput.focus();

            return;
        }

        showStatus("Searching for authorities...");

        try {

            const response = await fetch(
                "/api/authority_lookup",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({

                        address: address,

                        latitude: useGPS
                            ? detectedLatitude
                            : null,

                        longitude: useGPS
                            ? detectedLongitude
                            : null
                    })
                }
            );

            const data = await response.json();

            if (!response.ok) {

                showStatus(
                    data.message || "Could not find authority details.",
                    true
                );

                return;
            }

            // Update verified address
            if (data.address) {
                addressInput.value = data.address;
            }

            // Update MLA
            const mlaElement =
                document.getElementById("mla-name");

            if (mlaElement) {
                mlaElement.textContent =
                    data.mla_name || "Not available";
            }

            // Update MP
            const mpElement =
                document.getElementById("mp-name");

            if (mpElement) {
                mpElement.textContent =
                    data.mp_name || "Not available";
            }

            // Update department
            const departmentElement =
                document.getElementById("authority-department");

            if (departmentElement) {
                departmentElement.textContent =
                    data.department || "Not available";
            }

            const officerElement =
            document.getElementById("authority-officer");

            if (officerElement) {
             officerElement.textContent = "Shri Kartik M";
            }

            // Update PIN
            const pincodeElement =
                document.getElementById("authority-pincode");

            if (pincodeElement) {
                pincodeElement.textContent =
                    data.pincode || "590001";
            }

            // Update area
            const areaElement =
                document.getElementById("authority-area");

            if (areaElement) {
                areaElement.textContent =
                    data.area || "Belagavi City Corporation jurisdiction";
            }

            showStatus(
                data.message || "Authority search completed."
            );

            console.log("Authority details:", data);

        } catch (error) {

            console.error("Authority search error:", error);

            showStatus(
                "Unable to connect to the server. Please try again.",
                true
            );
        }
    }

    // =====================================
    // MANUAL SEARCH
    // =====================================

    searchButton.addEventListener("click", function () {

        // Manual search must not reuse old GPS coordinates.
        detectedLatitude = null;
        detectedLongitude = null;

        searchAuthority(addressInput.value, false);
    });

    addressInput.addEventListener("keydown", function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            detectedLatitude = null;
            detectedLongitude = null;

            searchAuthority(addressInput.value, false);
        }
    });

    // =====================================
// DEMO COLLEGE LOCATION
// =====================================

detectButton.addEventListener("click", function () {

    showStatus("Locating RLSI BCA College...");

    displayDemoDetails("college");

});

});