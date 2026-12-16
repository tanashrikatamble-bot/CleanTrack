
document.addEventListener("DOMContentLoaded", function () {

    // INSTALLATION CATEGORY FILTER

    const categorySelect =
        document.getElementById("installation-category");

    const facilitySelect =
        document.getElementById("installation-type");

    const facilities = {
        "Public Facility": [
            "Public Chairs / Benches",
            "Streetlights",
            "Dustbins",
            "CCTV Cameras",
            "Notice Boards",
            "Bus Shelters",
            "Public Drinking Water Facility"
        ],

        "Animal Facility": [
            "Animal Feeding Point",
            "Animal Water Point",
            "Animal Feeding and Water Point"
        ]
    };

    function updateFacilities() {

        const selectedCategory = categorySelect.value;

        facilitySelect.innerHTML =
            '<option value="">Select Facility</option>';

        if (!facilities[selectedCategory]) {
            return;
        }

        facilities[selectedCategory].forEach(function (facility) {

            const option = document.createElement("option");

            option.value = facility;
            option.textContent = facility;

            facilitySelect.appendChild(option);
        });
    }

    categorySelect.addEventListener("change", updateFacilities);

    // Set correct options when page loads
    updateFacilities();


    // ELEMENTS
    const gpsButton = document.getElementById("installation-gps");
    const gpsMessage = document.getElementById("installation-gps-message");

    const locationInput = document.getElementById("installation-location");
    const streetInput = document.getElementById("installation-street");
    const pincodeInput = document.getElementById("installation-pincode");
    const cityInput = document.getElementById("installation-city");
    const districtInput = document.getElementById("installation-district");
    const stateInput = document.getElementById("installation-state");
    const countryInput = document.getElementById("installation-country");

    const latitudeInput = document.getElementById("installation-latitude");
    const longitudeInput = document.getElementById("installation-longitude");

    const photoInput = document.getElementById("installation-photo");
    const preview = document.getElementById("installation-preview");


    // GPS LOCATION
    gpsButton.addEventListener("click", function () {

        if (!navigator.geolocation) {
            gpsMessage.textContent = "GPS is not supported by this browser.";
            return;
        }

        gpsButton.disabled = true;
        gpsMessage.textContent = "Detecting your location...";

        navigator.geolocation.getCurrentPosition(
            async function (position) {

                const latitude = position.coords.latitude;
                const longitude = position.coords.longitude;

                latitudeInput.value = latitude;
                longitudeInput.value = longitude;

                try {
                    const response = await fetch(
                        `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}`
                    );

                    if (!response.ok) {
                        throw new Error("Address lookup failed");
                    }

                    const data = await response.json();
                    const address = data.address || {};

                    const street =
                        address.road ||
                        address.pedestrian ||
                        address.footway ||
                        "";

                    const city =
                        address.city ||
                        address.town ||
                        address.village ||
                        address.municipality ||
                        "";

                    streetInput.value = street;
                    pincodeInput.value = address.postcode || "";
                    cityInput.value = city;
                    districtInput.value = address.state_district || "";
                    stateInput.value = address.state || "";
                    countryInput.value = address.country || "";

                    locationInput.value = data.display_name || "";

                    gpsMessage.textContent = data.display_name
                        ? "Location detected successfully."
                        : "GPS coordinates detected, but the address could not be found.";

                } catch (error) {
                    gpsMessage.textContent =
                        "Coordinates detected, but address lookup failed. Please enter the address manually.";
                }

                gpsButton.disabled = false;
            },

            function (error) {

                if (error.code === 1) {
                    gpsMessage.textContent = "Location permission was denied.";
                } else if (error.code === 2) {
                    gpsMessage.textContent = "Location information is unavailable.";
                } else {
                    gpsMessage.textContent = "Location request timed out. Please try again.";
                }

                gpsButton.disabled = false;
            },

            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 0
            }
        );
    });


    // PHOTO PREVIEW
    photoInput.addEventListener("change", function () {

        const file = photoInput.files[0];

        if (!file) {
            preview.style.display = "none";
            preview.removeAttribute("src");
            return;
        }

        if (!file.type.startsWith("image/")) {
            alert("Please select a valid image.");
            photoInput.value = "";
            preview.style.display = "none";
            return;
        }

        const reader = new FileReader();

        reader.onload = function (event) {
            preview.src = event.target.result;
            preview.style.display = "block";
        };

        reader.readAsDataURL(file);
    });

});
