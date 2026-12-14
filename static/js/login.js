// ==========================================
// FACULTY LEAVE MANAGEMENT SYSTEM
// LOGIN JAVASCRIPT
// ==========================================


// ==========================================
// SHOW / HIDE PASSWORD
// ==========================================

const passwordInput = document.getElementById("password");

const togglePassword =
    document.getElementById("togglePassword");


if (togglePassword && passwordInput) {

    togglePassword.addEventListener("click", function () {

        if (passwordInput.type === "password") {

            passwordInput.type = "text";

            togglePassword.classList.remove("fa-eye");

            togglePassword.classList.add(
                "fa-eye-slash"
            );

        } else {

            passwordInput.type = "password";

            togglePassword.classList.remove(
                "fa-eye-slash"
            );

            togglePassword.classList.add(
                "fa-eye"
            );

        }

    });

}


// ==========================================
// FORM VALIDATION
// ==========================================

const loginForm =
    document.querySelector("form");


if (loginForm) {

    loginForm.addEventListener(
        "submit",
        function (event) {

            const email =
                document.getElementById("email").value.trim();

            const password =
                document.getElementById("password").value.trim();


            if (email === "") {

                alert(
                    "Please enter your college email."
                );

                event.preventDefault();

                return;

            }


            if (password === "") {

                alert(
                    "Please enter your password."
                );

                event.preventDefault();

                return;

            }

        }
    );

}


// ==========================================
// LOGIN BUTTON LOADING
// ==========================================

const loginButton =
    document.querySelector(".login-button");


if (loginForm && loginButton) {

    loginForm.addEventListener(
        "submit",
        function () {

            loginButton.innerHTML =
                '<i class="fa-solid fa-spinner fa-spin"></i> Signing In...';

            loginButton.disabled = true;

        }
    );

}