// Get the modal
var modal = document.getElementById("myModal");

// Get the button that opens the modal
var btn = document.getElementById("openModalBtn");

// Get the <span> element that closes the modal
var span = document.getElementsByClassName("close")[0];

// Get the Next button
var nextBtn = document.getElementById("nextBtn");

// When the user clicks the button, open the modal 
btn.onclick = function() {
  modal.style.display = "flex";  // Use flex to center the modal
  modal.style.opacity = "1"; // Optional for smoother fade in
}

// When the user clicks on <span> (x), close the modal
span.onclick = function() {
  modal.style.display = "none";
  modal.style.opacity = "0"; // Optional for smoother fade out
}

// When the user clicks the Next button, show a message
nextBtn.onclick = function() {
  var email = document.getElementById("email").value;
  var message = document.getElementById("message").value;

  if(email && message) {
    alert("Next step: Email: " + email + "\nMessage: " + message);
    modal.style.display = "none";
  } else {
    alert("Please fill in both fields.");
  }
}

// When the user clicks anywhere outside of the modal, close it
window.onclick = function(event) {
  if (event.target == modal) {
    modal.style.display = "none";
  }
}
