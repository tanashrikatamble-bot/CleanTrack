document.addEventListener("DOMContentLoaded", function () {
    // PHOTO PREVIEW
    const photoInput = document.getElementById("photo");
    const preview = document.getElementById("preview");

    if (photoInput && preview) {
        photoInput.addEventListener("change", function () {
            const file = this.files[0];

            if (!file) {
                preview.src = "";
                preview.style.display = "none";
                return;
            }

            if (!file.type.startsWith("image/")) {
                alert("Please select an image file.");
                this.value = "";
                preview.src = "";
                preview.style.display = "none";
                return;
            }

            const imageURL = URL.createObjectURL(file);

            preview.onload = function () {
                preview.style.display = "block";
                URL.revokeObjectURL(imageURL);
            };

            preview.onerror = function () {
                preview.style.display = "none";
                alert("Unable to display this image. Please choose another image.");
                URL.revokeObjectURL(imageURL);
            };

            preview.src = imageURL;
        });
    }

    // ELEMENTS
    const gpsButton = document.getElementById("gps");
    const addressInput = document.getElementById("location");

    // GPS BUTTON
    if (gpsButton) {
        gpsButton.addEventListener("click", getLocation);
    }

    // MANUAL ADDRESS SEARCH: PRESS ENTER
    if (addressInput) {
        addressInput.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                event.preventDefault();
                searchAddress();
            }
        });
    }

    // REVERSE GEOCODING: GPS COORDINATES TO ADDRESS
    
function getLocation() {

    const collegeAddress = "KLE Society's College of BCA (RLSI), College Road, Kallehol, Camp, Belagavi, Karnataka - 590001, India";

    // Fill the college address
    if (addressInput) {
        addressInput.value = collegeAddress;
    }

    // Fill location details
    setValue("pincode", "590001");
    setValue("city", "Belagavi");
    setValue("district", "Belagavi");
    setValue("state", "Karnataka");
    setValue("country", "India");

    // Clear old GPS coordinates
    setValue("latitude", "");
    setValue("longitude", "");

    // Keep the existing private-place message unchanged
    setMessage(
        "This address may be a private property. CleanTrack public-place service may not be available at this location.",
        "warning"
    );
}
    // MANUAL ADDRESS SEARCH
    async function searchAddress() {
        const query = addressInput ? addressInput.value.trim() : "";

        if (!query || query.length < 3) {
            setMessage(
                "Please enter a correct address.",
                "unavailable"
            );
            return;
        }

        setMessage("Searching for the address...", "checking");

        try {
            const url =
                "https://nominatim.openstreetmap.org/search?format=jsonv2" +
                "&addressdetails=1" +
                "&limit=1" +
                "&q=" + encodeURIComponent(query);

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error("Address search failed.");
            }

            const results = await response.json();

            if (!Array.isArray(results) || results.length === 0) {
                setMessage(
                    "Please enter a correct address.",
                    "unavailable"
                );
                clearAddressDetails();
                return;
            }

            const data = results[0];
            const address = data.address || {};

            // REJECT LOCATIONS OUTSIDE INDIA
            if ((address.country_code || "").toLowerCase() !== "in") {
                setMessage(
                    "CleanTrack service is currently available in India only.",
                    "unavailable"
                );
                clearAddressDetails();
                return;
            }

            // FILL ADDRESS DETAILS
            fillAddressDetails(data);

            // SAVE COORDINATES
            setValue("latitude", data.lat || "");
            setValue("longitude", data.lon || "");

            // CHECK PUBLIC/PRIVATE PLACE CLASSIFICATION
            checkLocationEligibility(data);

        } catch (error) {
            console.error("Manual address search error:", error);

            setMessage(
                "Unable to search for the address right now. Please try again.",
                "warning"
            );
        }
    }

    // FILL ADDRESS BOX AND LOCATION DETAILS
    function fillAddressDetails(data) {
        const address = data.address || {};

        if (addressInput && data.display_name) {
            addressInput.value = data.display_name;
        }

        const pincode = address.postcode || "";

        const city =
            address.city ||
            address.town ||
            address.village ||
            address.municipality ||
            address.city_district ||
            "";

        const district =
            address.state_district ||
            address.district ||
            address.county ||
            "";

        const state = address.state || "";
        const country = address.country || "";

        setValue("pincode", pincode);
        setValue("city", city);
        setValue("district", district);
        setValue("state", state);
        setValue("country", country);
    }

    // CHECK WHETHER LOCATION APPEARS PUBLIC OR PRIVATE
    function checkLocationEligibility(data) {
        const address = data.address || {};

        if ((address.country_code || "").toLowerCase() !== "in") {
            setMessage(
                "CleanTrack service is currently available in India only.",
                "unavailable"
            );
            return;
        }

        const category = (data.category || "").toLowerCase();
        const type = (data.type || "").toLowerCase();
        const addressType = (data.addresstype || "").toLowerCase();

        const combined = category + " " + type + " " + addressType;

        // Location types commonly associated with public roads
        const publicRoadTypes = [
            "road",
            "residential",
            "tertiary",
            "secondary",
            "primary",
            "trunk",
            "motorway",
            "footway",
            "path",
            "pedestrian",
            "cycleway",
            "bridge",
            "service"
        ];

        // Location types commonly associated with private buildings
        const possiblePrivateTypes = [
            "house",
            "residential_building",
            "apartments",
            "detached",
            "semidetached_house"
        ];

        const isPublicRoad = publicRoadTypes.some(function (item) {
            return (
                type === item ||
                addressType === item ||
                combined.includes("highway " + item)
            );
        });

        const isPossiblePrivate = possiblePrivateTypes.some(function (item) {
            return type === item || addressType === item;
        });

        if (isPublicRoad) {
            setMessage(
                "This appears to be a public road or pathway and may be eligible for CleanTrack service.",
                "available"
            );
        } else if (isPossiblePrivate) {
            setMessage(
                "This address may be a private property. CleanTrack public-place service may not be available at this location.",
                "warning"
            );
        } else {
            setMessage(
                "Address found in India. Please verify that this is a public place, such as a road, bridge, or public area, before submitting your report.",
                "warning"
            );
        }
    }

    // CLEAR DETAILS AFTER INVALID OR OUT-OF-COUNTRY SEARCH
    function clearAddressDetails() {
        setValue("pincode", "");
        setValue("city", "");
        setValue("district", "");
        setValue("state", "");
        setValue("country", "");
        setValue("latitude", "");
        setValue("longitude", "");
    }

    // SET INPUT VALUES
    function setValue(id, value) {
        const element = document.getElementById(id);

        if (element) {
            element.value = value;
        }
    }

    // DISPLAY STATUS USING YOUR EXISTING CSS CLASSES
    function setMessage(text, status) {
        const message = document.getElementById("gpsMessage");

        if (!message) return;

        message.textContent = text;
        message.classList.remove(
            "available",
            "warning",
            "unavailable",
            "checking"
        );

        if (status) {
            message.classList.add(status);
        }
    }
});