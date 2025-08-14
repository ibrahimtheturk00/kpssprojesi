let timer;
let timerInterval;
let timeLeft = 25 * 60; // 25 dakika
let isRunning = false;
const totalMinutes = 25;
const segments = 300;

const timerDisplay = document.getElementById("timer");
const startBtn = document.getElementById("start");
const stopBtn = document.getElementById("stop");
const breakMessage = document.getElementById("break-message");
const progressBar = document.getElementById("progress-bar");

// Progress bar segmentlerini oluştur
for (let i = 0; i < segments; i++) {
    const div = document.createElement("div");
    div.classList.add("progress-segment");
    progressBar.appendChild(div);
}
const segmentDivs = document.querySelectorAll(".progress-segment");

// Timer gösterimini güncelle
function updateTimerDisplay() {
    let minutes = Math.floor(timeLeft / 60);
    let seconds = timeLeft % 60;
    timerDisplay.textContent = `${String(minutes).padStart(2,'0')}:${String(seconds).padStart(2,'0')}`;
}

// Progress bar güncelleme
function updateProgress() {
    const elapsed = totalMinutes*60 - timeLeft;
    const filledSegments = Math.floor((elapsed / (totalMinutes*60)) * segments);

    segmentDivs.forEach((div, index) => {
        div.style.backgroundColor = index < filledSegments ? "#76c7c0" : "#eee";
    });
}

// Timer başlat
function startTimer() {
    if (isRunning) return;
    isRunning = true;
    startBtn.disabled = true;
    stopBtn.disabled = false;
    document.getElementById("timer").classList.add("active");

    fetch("/start_session"); // backend'e başlatma bildirimi

    timerInterval = setInterval(() => {
        timeLeft--;
        updateTimerDisplay();
        updateProgress();

        if (timeLeft <= 0) {
            clearInterval(timerInterval);
            isRunning = false;
            document.getElementById("timer").classList.remove("active");
            breakMessage.style.display = "block";
            new Audio("https://www.soundjay.com/buttons/sounds/beep-07.mp3").play();
            fetch("/end_session"); // backend'e bitiş bildirimi
        }
    }, 1000);
}

// Timer durdur
function stopTimer() {
    clearInterval(timerInterval);
    isRunning = false;
    startBtn.disabled = false;
    stopBtn.disabled = true;
    timeLeft = totalMinutes * 60;
    updateTimerDisplay();
    updateProgress();
    document.getElementById("timer").classList.remove("active");
    breakMessage.style.display = "none";
    fetch("/end_session");
}

// Buton eventleri
startBtn.addEventListener("click", startTimer);
stopBtn.addEventListener("click", stopTimer);

// Sayfa yüklendiğinde
updateTimerDisplay();
updateProgress();
