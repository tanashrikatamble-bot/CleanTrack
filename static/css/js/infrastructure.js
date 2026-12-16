
// =====================================
// CleanTrack - Infrastructure Complaints
// =====================================

document.addEventListener("DOMContentLoaded", function () {
    
    // Get HTML elements
    const gpsButton = document.getElementById("infrastructure-gps");
    const gpsMessage = document.getElementById("infrastructure-gps-message");

    const locationInput = document.getElementById("infrastructure-location");
    const streetInput = document.getElementById("infrastructure-street");
    const pincodeInput = document.getElementById("infrastructure-pincode");
    const cityInput = document.getElementById("infrastructure-city");
    const districtInput = document.getElementById("infrastructure-district");
    const stateInput = document.getElementById("infrastructure-state");
    const countryInput = document.getElementById("infrastructure-country");

    const latitudeInput = document.getElementById("infrastructure-latitude");
    const longitudeInput = document.getElementById("infrastructure-longitude");

    const photoInput = document.getElementById("infrastructure-photo");
    const photoPreview = document.getElementById("infrastructure-preview");


    // =====================================
    // GPS LOCATION DETECTION
    // =====================================

    if (gpsButton) {

        gpsButton.addEventListener("click", function () {

            if (!navigator.geolocation) {
                gpsMessage.textContent =
                    "Your browser does not support location detection.";
                return;
            }

            gpsMessage.textContent = "Detecting your location...";
            gpsButton.disabled = true;

            navigator.geolocation.getCurrentPosition(

                async function (position) {

                    const latitude = position.coords.latitude;
                    const longitude = position.coords.longitude;

                    latitudeInput.value = latitude;
                    longitudeInput.value = longitude;

                    try {

                        const response = await fetch(
                            `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}&addressdetails=1`
                        );

                        if (!response.ok) {
                            throw new Error("Address lookup failed");
                        }

                        const data = await response.json();
                        const address = data.address || {};

                        // Complete address
                        locationInput.value = data.display_name || "";

                        // Street
                        streetInput.value =
                            address.road ||
                            address.pedestrian ||
                            address.residential ||
                            address.footway ||
                            "";

                        // PIN code
                        pincodeInput.value = address.postcode || "";

                        // City
                        cityInput.value =
                            address.city ||
                            address.town ||
                            address.village ||
                            address.municipality ||
                            "";

                        // District
                        districtInput.value =
                            address.state_district ||
                            address.county ||
                            "";

                        // State
                        stateInput.value = address.state || "";

                        // Country
                        countryInput.value = address.country || "";

                        gpsMessage.textContent =
                            "Location detected successfully! Please verify the address.";

                    } catch (error) {

                        gpsMessage.textContent =
                            "Coordinates detected, but the address could not be retrieved. Enter it manually.";

                    }

                    gpsButton.disabled = false;
                },

                function (error) {

                    if (error.code === 1) {
                        gpsMessage.textContent =
                            "Location permission denied. Please allow location access.";
                    } else if (error.code === 2) {
                        gpsMessage.textContent =
                            "Location is unavailable. Please try again.";
                    } else if (error.code === 3) {
                        gpsMessage.textContent =
                            "Location request timed out. Please try again.";
                    } else {
                        gpsMessage.textContent =
                            "Unable to detect location.";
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

    }


    // =====================================
    // PHOTO PREVIEW
    // =====================================

    if (photoInput && photoPreview) {

        photoInput.addEventListener("change", function () {

            const file = photoInput.files[0];

            if (!file) {
                photoPreview.style.display = "none";
                photoPreview.src = "";
                return;
            }

            if (!file.type.startsWith("image/")) {
                alert("Please select a valid image.");
                photoInput.value = "";
                photoPreview.style.display = "none";
                return;
            }

            const reader = new FileReader();

            reader.onload = function (event) {
                photoPreview.src = event.target.result;
                photoPreview.style.display = "block";
            };

            reader.readAsDataURL(file);

        });

    }

});
