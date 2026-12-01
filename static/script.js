
function selectCourse(courseName) {
    document.getElementById("course").value = courseName;

    document.getElementById("contact").scrollIntoView({
        behavior: "smooth"
    });
}

const enquiryForm = document.getElementById("enquiryForm");
const formMessage = document.getElementById("formMessage");

enquiryForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const formData = new FormData(enquiryForm);

    const enquiry = Object.fromEntries(formData.entries());

    try {
        const response = await fetch("/submit-enquiry", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(enquiry)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || "Submission failed");
        }

        formMessage.textContent = result.message;
        enquiryForm.reset();

    } catch (error) {
        formMessage.textContent =
            "Unable to submit. Please try again.";
        console.error(error);
    }
});
