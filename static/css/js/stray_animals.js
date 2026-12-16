
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // CLEANTRACK - STRAY ANIMALS
    // GPS LOCATION + PHOTO PREVIEW
    // =====================================

    const gpsButton = document.getElementById("animal-gps");

    const locationInput =
        document.getElementById("animal-location");

    const gpsMessage =
        document.getElementById("animal-gps-message");

    const pincodeInput =
        document.getElementById("animal-pincode");

    const cityInput =
        document.getElementById("animal-city");

    const districtInput =
        document.getElementById("animal-district");

    const stateInput =
        document.getElementById("animal-state");

    const countryInput =
        document.getElementById("animal-country");

    const latitudeInput =
        document.getElementById("animal-latitude");

    const longitudeInput =
        document.getElementById("animal-longitude");

    const photoInput =
        document.getElementById("animal-photo");

    const photoPreview =
        document.getElementById("animal-preview");


    // =====================================
    // LOCATION MESSAGE
    // =====================================

    function showMessage(message, type) {

        gpsMessage.textContent = message;

        gpsMessage.className =
            "animal-location-message " + type;
    }


    // =====================================
    // CLEAR OLD LOCATION DETAILS
    // =====================================

    function clearLocationDetails() {

        pincodeInput.value = "";
        cityInput.value = "";
        districtInput.value = "";
        stateInput.value = "";
        countryInput.value = "";

        latitudeInput.value = "";
        longitudeInput.value = "";
    }


    // =====================================
    // GPS LOCATION DETECTION
    // =====================================

    gpsButton.addEventListener("click", function () {

        if (!navigator.geolocation) {

            showMessage(
                "GPS location is not supported by this browser.",
                "unavailable"
            );

            return;
        }

        gpsButton.disabled = true;
        gpsButton.textContent = "Detecting...";

        clearLocationDetails();

        showMessage(
            "Detecting your current location. Please wait...",
            "checking"
        );


        navigator.geolocation.getCurrentPosition(

            async function (position) {

                const latitude = position.coords.latitude;
                const longitude = position.coords.longitude;

                latitudeInput.value = latitude;
                longitudeInput.value = longitude;

                try {

                    const response = await fetch(
                        "https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat="
                        + latitude
                        + "&lon="
                        + longitude
                        + "&addressdetails=1"
                    );

                    if (!response.ok) {
                        throw new Error("Location lookup failed.");
                    }

                    const data = await response.json();

                    const address = data.address || {};

                    // Street and area

                    const street =
                        address.road ||
                        address.pedestrian ||
                        address.residential ||
                        address.footway ||
                        "";

                    const area =
                        address.suburb ||
                        address.neighbourhood ||
                        address.village ||
                        address.town ||
                        address.hamlet ||
                        "";

                    const city =
                        address.city ||
                        address.town ||
                        address.village ||
                        address.municipality ||
                        "";

                    const district =
                        address.state_district ||
                        address.county ||
                        "";

                    const state =
                        address.state || "";

                    const country =
                        address.country || "";

                    const pincode =
                        address.postcode || "";


                    // Build readable location

                    const locationParts = [
                        street,
                        area,
                        city,
                        district,
                        state,
                        country
                    ].filter(Boolean);

                    locationInput.value =
                        locationParts.join(", ") ||
                        data.display_name ||
                        "Location detected";


                    // Fill location fields

                    pincodeInput.value = pincode;
                    cityInput.value = city;
                    districtInput.value = district;
                    stateInput.value = state;
                    countryInput.value = country;


                    showMessage(
                        "Location detected successfully. Please verify the animal's actual location before submitting.",
                        "available"
                    );

                }

                catch (error) {

                    showMessage(
                        "GPS coordinates detected, but the address could not be retrieved. Please enter the address manually.",
                        "warning"
                    );

                }

                finally {

                    gpsButton.disabled = false;
                    gpsButton.textContent = "📍 GPS";

                }

            },


            function (error) {

                let message =
                    "Unable to detect your location.";

                if (error.code === 1) {
                    message =
                        "Location permission denied. Please allow location access in your browser.";
                }

                else if (error.code === 2) {
                    message =
                        "Your current location is unavailable. Check your device location settings.";
                }

                else if (error.code === 3) {
                    message =
                        "Location detection timed out. Please try again.";
                }

                showMessage(message, "unavailable");

                gpsButton.disabled = false;
                gpsButton.textContent = "📍 GPS";

            },

            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 0
            }

        );

    });


    // =====================================
    // ANIMAL PHOTO PREVIEW
    // =====================================

    photoInput.addEventListener("change", function () {

        const file = photoInput.files[0];

        if (!file) {

            photoPreview.src = "";
            photoPreview.style.display = "none";

            return;
        }

        if (!file.type.startsWith("image/")) {

            alert("Please select a valid image.");

            photoInput.value = "";
            photoPreview.src = "";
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


});
