import os
import json
from flask import Flask, request, jsonify, render_template_string, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename
from datetime import datetime
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('data', exist_ok=True)
os.makedirs('data/listening', exist_ok=True)

ADMIN_PASSWORD = "teacher123"

# Файлы для хранения данных
ANSWERS_FILE = "data/answers.json"
DEADLINES_FILE = "data/deadlines.json"
VOCAB_FILE = "data/vocab.json"
GRAMMAR_FILE = "data/grammar.json"
SPEAKING_FILE = "data/speaking.json"
READING_FILE = "data/reading.json"
LISTENING_FILES_FILE = "data/listening_files.json"
PRONUNCIATION_FILE = "data/pronunciation.json"
WRITING_FILE = "data/writing.json"
FEEDBACK_FILE = "data/feedback.json"

def init_json(filepath, default):
    if not os.path.exists(filepath):
        with open(filepath, 'w') as f:
            json.dump(default, f)

init_json(ANSWERS_FILE, [])
init_json(DEADLINES_FILE, {})
init_json(VOCAB_FILE, [
    {"word": "tech savvy", "definition": "Skilled in using digital technology."},
    {"word": "digital native", "definition": "Born during the age of digital technology."},
    {"word": "algorithm", "definition": "Set of rules for problem-solving."},
    {"word": "spreadsheet", "definition": "Electronic document with rows and columns."},
    {"word": "adblocker", "definition": "Software that blocks ads."},
    {"word": "cloud library", "definition": "Remote digital storage service."}
])
init_json(GRAMMAR_FILE, {
    "task": "Rewrite the sentences in reported speech:\n1. 'I can't find the app,' said Tom.\n2. 'Does this app work offline?' asked Anna.\n3. 'I will check the settings tomorrow,' said Tom."
})
init_json(SPEAKING_FILE, ["Kaspi.kz", "Wildberries", "Yandex Go", "Halyk Bank", "2GIS", "Telegram"])
init_json(READING_FILE, {"text": "", "questions": []})
init_json(LISTENING_FILES_FILE, [])
init_json(PRONUNCIATION_FILE, {"word": "example", "phrase": "Record your pronunciation"})
init_json(WRITING_FILE, {"topic": "", "prompt": ""})
init_json(FEEDBACK_FILE, [])

def load_json(filepath): 
    with open(filepath, 'r') as f:
        return json.load(f)

def save_json(filepath, data):
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

# ------------------- HTML шаблон для ученика (8 сегментов) -------------------
STUDENT_PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>EngNest · домашние задания по английскому</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: linear-gradient(145deg, #0b1120 0%, #19233c 100%);
            font-family: 'Inter', 'Segoe UI', sans-serif;
            padding: 2rem 1rem;
            min-height: 100vh;
            color: #f0f3fa;
        }
        .container { max-width: 1300px; margin: 0 auto; }
        .header h1 {
            font-size: 2.4rem;
            font-weight: 700;
            background: linear-gradient(135deg, #ffffff, #a5d8ff);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            text-align: center;
            letter-spacing: 2px;
        }
        .header p {
            text-align: center;
            font-size: 0.8rem;
            color: #9eb1d3;
            margin-top: 0.2rem;
        }
        .name-card {
            background: rgba(255,255,255,0.08);
            backdrop-filter: blur(8px);
            border-radius: 2rem;
            padding: 0.6rem 1.2rem;
            margin: 1rem 0;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: center;
            gap: 1rem;
            border: 1px solid rgba(93,173,226,0.3);
        }
        .name-card input {
            background: #0f172a;
            border: 1px solid #3b82f6;
            border-radius: 2rem;
            padding: 0.5rem 1rem;
            width: 250px;
            color: white;
        }
        button {
            background: linear-gradient(95deg, #3b82f6, #6366f1);
            border: none;
            border-radius: 2rem;
            padding: 0.5rem 1rem;
            font-weight: 600;
            cursor: pointer;
            color: white;
        }
        .segments {
            display: flex;
            flex-wrap: wrap;
            gap: 0.8rem;
            justify-content: center;
            margin: 1rem 0;
        }
        .segment-card {
            background: rgba(20,30,55,0.6);
            backdrop-filter: blur(8px);
            border-radius: 1.5rem;
            padding: 0.5rem 0.8rem;
            width: 110px;
            text-align: center;
            cursor: pointer;
            border: 1px solid rgba(59,130,246,0.4);
            transition: 0.1s;
        }
        .segment-card i { font-size: 1.3rem; margin-bottom: 0.2rem; }
        .segment-card h2 { font-size: 0.8rem; }
        .segment-card.active {
            border-color: #facc15;
            background: rgba(250,204,21,0.15);
        }
        .content-panel {
            background: rgba(15,25,45,0.7);
            backdrop-filter: blur(10px);
            border-radius: 1.5rem;
            padding: 1.2rem;
            margin-top: 1rem;
            border: 1px solid #3b82f680;
            display: none;
        }
        .content-panel.active-panel { display: block; }
        .section-title {
            font-size: 1.2rem;
            border-left: 4px solid #facc15;
            padding-left: 0.8rem;
            margin-bottom: 1rem;
        }
        .vocab-item {
            background: #0f172a;
            border-radius: 1rem;
            padding: 0.8rem;
            margin-bottom: 0.8rem;
            border: 1px solid #334155;
        }
        .vocab-def { margin-bottom: 0.3rem; font-size: 0.9rem; }
        .vocab-input {
            width: 60%;
            background: #0a0f1c;
            border: 1px solid #3b82f6;
            border-radius: 1rem;
            padding: 0.3rem 0.8rem;
            color: white;
        }
        .vocab-check-btn { background: #3b82f6; margin-left: 0.5rem; padding: 0.2rem 0.8rem; font-size: 0.7rem; }
        .vocab-feedback { margin-left: 0.5rem; font-size: 0.7rem; }
        .task-card { background: #0f172a; border-radius: 1rem; padding: 1rem; border: 1px solid #334155; margin-bottom: 1rem; }
        textarea, .text-input {
            width: 100%;
            background: #0a0f1c;
            border: 1px solid #3b82f6;
            border-radius: 1rem;
            padding: 0.5rem;
            color: white;
            margin: 0.5rem 0;
        }
        .record-controls { display: flex; gap: 0.8rem; justify-content: center; margin: 0.8rem 0; flex-wrap: wrap; }
        .random-app-name {
            background: #1e293b;
            display: inline-block;
            padding: 0.2rem 0.8rem;
            border-radius: 2rem;
            color: #facc15;
            margin: 0.5rem 0;
        }
        .submit-btn {
            background: #10b981;
            width: 100%;
            margin-top: 0.8rem;
            padding: 0.5rem;
        }
        audio { width: 100%; margin-top: 0.5rem; }
        .reading-text { background: #1a253f; padding: 0.8rem; border-radius: 1rem; margin-bottom: 1rem; white-space: pre-wrap; }
        .reading-question { margin: 0.8rem 0; }
        .option {
            background: #0f172a;
            border: 1px solid #3b82f6;
            border-radius: 2rem;
            padding: 0.2rem 0.8rem;
            display: inline-block;
            margin-right: 0.5rem;
            cursor: pointer;
        }
        .option.selected { background: #3b82f6; }
        .audio-item { background: #0f172a; border-radius: 0.8rem; padding: 0.8rem; margin-bottom: 0.8rem; }
        .teacher-comment { background: #2d3748; border-radius: 0.8rem; padding: 0.6rem; margin-bottom: 0.6rem; border-left: 3px solid #facc15; }
        .deadline-info { font-size: 0.7rem; background: #1e293b; border-radius: 1rem; padding: 0.3rem; text-align: center; margin-bottom: 0.8rem; }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>EngNest</h1>
        <p>homework for English learners</p>
    </div>
    <div class="name-card">
        <i class="fas fa-user-astronaut"></i>
        <input type="text" id="studentName" placeholder="Your full name">
    </div>
    <div class="segments" id="segmentsContainer"></div>
    <div id="dynamicPanels"></div>
</div>

<script>
    let deadlines = {};
    let vocabData = [];
    let grammarTask = "";
    let speakingApps = [];
    let readingData = null;
    let listeningFiles = [];
    let pronunciationTask = { word: "", phrase: "" };
    let writingTask = { topic: "", prompt: "" };
    let allFeedback = [];

    let vocabAttempts = [];
    let vocabAnswers = [];
    let audioBlob = null;

    async function fetchData() {
        const res = await fetch("/api/student-data");
        const data = await res.json();
        deadlines = data.deadlines;
        vocabData = data.vocab;
        grammarTask = data.grammar.task;
        speakingApps = data.speaking;
        readingData = data.reading;
        listeningFiles = data.listening;
        pronunciationTask = data.pronunciation;
        writingTask = data.writing;
        allFeedback = data.feedback;
        vocabAttempts = new Array(vocabData.length).fill(0);
        vocabAnswers = new Array(vocabData.length).fill("");
        renderSegments();
        renderPanels();
    }

    function renderSegments() {
        const segments = ["Vocabulary", "Grammar", "Speaking", "Reading", "Listening", "Pronunciation", "Writing", "Feedback"];
        const container = document.getElementById("segmentsContainer");
        container.innerHTML = "";
        segments.forEach(seg => {
            const key = seg.toLowerCase();
            const card = document.createElement("div");
            card.className = "segment-card";
            card.setAttribute("data-panel", key);
            let icon = "fa-book-open";
            if (seg === "Grammar") icon = "fa-code";
            else if (seg === "Speaking") icon = "fa-microphone-alt";
            else if (seg === "Reading") icon = "fa-headphones";
            else if (seg === "Listening") icon = "fa-headphones";
            else if (seg === "Pronunciation") icon = "fa-microphone";
            else if (seg === "Writing") icon = "fa-pen-fancy";
            else if (seg === "Feedback") icon = "fa-comment-dots";
            card.innerHTML = `<i class="fas ${icon}"></i><h2>${seg}</h2>`;
            container.appendChild(card);
        });
        attachClick();
        document.querySelector(".segment-card[data-panel='vocabulary']").click();
    }

    function attachClick() {
        document.querySelectorAll(".segment-card").forEach(card => {
            card.onclick = () => {
                const panelId = card.dataset.panel;
                document.querySelectorAll(".content-panel").forEach(p => p.classList.remove("active-panel"));
                const panel = document.getElementById(`panel-${panelId}`);
                if (panel) panel.classList.add("active-panel");
                document.querySelectorAll(".segment-card").forEach(c => c.classList.remove("active"));
                card.classList.add("active");
                if (panelId === "reading") renderReadingPanel();
                if (panelId === "listening") renderListeningPanel();
                if (panelId === "pronunciation") renderPronunciationPanel();
                if (panelId === "writing") renderWritingPanel();
                if (panelId === "feedback") renderFeedbackPanel();
            };
        });
    }

    function renderPanels() {
        const container = document.getElementById("dynamicPanels");
        container.innerHTML = `
            <div id="panel-vocabulary" class="content-panel"><div class="section-title">Vocabulary</div><div id="vocabList"></div><button id="submitVocabBtn" class="submit-btn">Submit Vocabulary</button></div>
            <div id="panel-grammar" class="content-panel"><div class="section-title">Grammar</div><div class="task-card"><div class="dialogue" style="background:#1a253f; padding:0.8rem; border-radius:1rem; white-space:pre-wrap;">${grammarTask.replace(/\\n/g, '<br>')}</div><textarea id="grammarAnswer" rows="4" placeholder="Write your answer..."></textarea><button id="submitGrammarBtn" class="submit-btn">Submit Grammar</button></div></div>
            <div id="panel-speaking" class="content-panel"><div class="section-title">Speaking</div><div class="task-card"><p>Your random app: <span class="random-app-name" id="randomAppName"></span></p><div class="record-controls"><button id="startRecordBtn">Start</button><button id="stopRecordBtn" disabled>Stop</button><button id="playRecordBtn" disabled>Play</button></div><audio id="audioPlayback" controls style="display:none;"></audio><div id="speakingFeedback"></div><button id="submitSpeakingBtn" class="submit-btn">Submit Speaking</button></div></div>
            <div id="panel-reading" class="content-panel"><div class="section-title">Reading</div><div id="readingContainer" class="task-card">Loading...</div><button id="submitReadingBtn" class="submit-btn">Submit Reading</button></div>
            <div id="panel-listening" class="content-panel"><div class="section-title">Listening</div><div id="listeningContainer" class="task-card">Loading...</div></div>
            <div id="panel-pronunciation" class="content-panel"><div class="section-title">Pronunciation</div><div id="pronunciationContainer" class="task-card">Loading...</div><button id="submitPronunciationBtn" class="submit-btn">Submit Pronunciation</button></div>
            <div id="panel-writing" class="content-panel"><div class="section-title">Writing</div><div id="writingContainer" class="task-card">Loading...</div><button id="submitWritingBtn" class="submit-btn">Submit Writing</button></div>
            <div id="panel-feedback" class="content-panel"><div class="section-title">Feedback</div><div id="feedbackContainer" class="task-card">Loading...</div></div>
        `;
        renderVocab();
        setupSpeaking();
        document.getElementById("submitVocabBtn").onclick = submitVocab;
        document.getElementById("submitGrammarBtn").onclick = submitGrammar;
        document.getElementById("submitSpeakingBtn").onclick = submitSpeaking;
        document.getElementById("submitReadingBtn").onclick = submitReading;
        document.getElementById("submitPronunciationBtn").onclick = submitPronunciation;
        document.getElementById("submitWritingBtn").onclick = submitWriting;
    }

    function renderVocab() {
        const container = document.getElementById("vocabList");
        container.innerHTML = "";
        vocabData.forEach((item, idx) => {
            const div = document.createElement("div");
            div.className = "vocab-item";
            div.innerHTML = `
                <div class="vocab-def">${item.definition}</div>
                <input type="text" class="vocab-input" data-idx="${idx}" placeholder="Your answer..." value="${vocabAnswers[idx]}">
                <button class="vocab-check-btn" data-idx="${idx}">Check</button>
                <span class="vocab-feedback" id="vocab-fb-${idx}"></span>
            `;
            container.appendChild(div);
        });
        document.querySelectorAll(".vocab-check-btn").forEach(btn => {
            btn.onclick = () => {
                const idx = parseInt(btn.dataset.idx);
                const input = document.querySelector(`.vocab-input[data-idx='${idx}']`);
                const answer = input.value.trim().toLowerCase();
                const correct = vocabData[idx].word.toLowerCase();
                const fbSpan = document.getElementById(`vocab-fb-${idx}`);
                if (answer === correct) {
                    fbSpan.innerHTML = "✓ Correct";
                    fbSpan.style.color = "#4ade80";
                } else {
                    vocabAttempts[idx]++;
                    if (vocabAttempts[idx] >= 2) {
                        fbSpan.innerHTML = `✗ Hint: starts with '${correct[0]}'`;
                        fbSpan.style.color = "#facc15";
                    } else {
                        fbSpan.innerHTML = "✗ Wrong, try again";
                        fbSpan.style.color = "#f87171";
                    }
                }
                vocabAnswers[idx] = answer;
                saveProgress();
            };
        });
    }

    function setupSpeaking() {
        let mediaRecorder, audioChunks;
        const startBtn = document.getElementById("startRecordBtn");
        const stopBtn = document.getElementById("stopRecordBtn");
        const playBtn = document.getElementById("playRecordBtn");
        const audioPlay = document.getElementById("audioPlayback");
        const speakFeed = document.getElementById("speakingFeedback");
        const randomAppSpan = document.getElementById("randomAppName");
        if (speakingApps.length) randomAppSpan.innerText = speakingApps[Math.floor(Math.random() * speakingApps.length)];
        else randomAppSpan.innerText = "No apps set";
        startBtn.onclick = async () => {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);
                audioChunks = [];
                mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
                mediaRecorder.onstop = () => {
                    audioBlob = new Blob(audioChunks, { type: "audio/webm" });
                    const url = URL.createObjectURL(audioBlob);
                    audioPlay.src = url;
                    audioPlay.style.display = "block";
                    playBtn.disabled = false;
                    speakFeed.innerHTML = "Ready.";
                    stream.getTracks().forEach(t=>t.stop());
                };
                mediaRecorder.start();
                startBtn.disabled = true; stopBtn.disabled = false; playBtn.disabled = true;
                speakFeed.innerHTML = "Recording...";
            } catch(e) { speakFeed.innerHTML = "Microphone access needed."; }
        };
        stopBtn.onclick = () => { if(mediaRecorder && mediaRecorder.state !== "inactive") { mediaRecorder.stop(); startBtn.disabled = false; stopBtn.disabled = true; } };
        playBtn.onclick = () => { if(audioPlay.src) audioPlay.play(); };
    }

    function renderReadingPanel() {
        const container = document.getElementById("readingContainer");
        if (!readingData || !readingData.text) { container.innerHTML = "<div>No reading task yet.</div>"; return; }
        let html = `<div class="reading-text">${readingData.text}</div>`;
        readingData.questions.forEach((q, idx) => {
            html += `<div class="reading-question"><strong>${q.text}</strong><div class="options" data-qidx="${idx}">`;
            (q.options || []).forEach(opt => {
                html += `<span class="option" data-opt="${opt}">${opt}</span>`;
            });
            html += `</div><input type="text" class="reading-input" data-qidx="${idx}" placeholder="Your answer (if not multiple choice)"></div>`;
        });
        container.innerHTML = html;
        document.querySelectorAll(".option").forEach(opt => {
            opt.onclick = () => {
                const parent = opt.parentElement;
                parent.querySelectorAll(".option").forEach(o => o.classList.remove("selected"));
                opt.classList.add("selected");
                saveProgress();
            };
        });
        document.querySelectorAll(".reading-input").forEach(inp => inp.addEventListener("input", saveProgress));
    }

    function renderListeningPanel() {
        const container = document.getElementById("listeningContainer");
        if (!listeningFiles.length) { container.innerHTML = "<div>No audio files yet.</div>"; return; }
        let html = "";
        listeningFiles.forEach(file => {
            html += `<div class="audio-item"><div>${file}</div><audio controls src="/uploads/listening/${file}"></audio></div>`;
        });
        container.innerHTML = html;
    }

    function renderPronunciationPanel() {
        const container = document.getElementById("pronunciationContainer");
        container.innerHTML = `
            <p><strong>Word/phrase to pronounce:</strong> ${pronunciationTask.word}</p>
            <div class="record-controls">
                <button id="pronStartBtn">Record</button>
                <button id="pronStopBtn" disabled>Stop</button>
                <button id="pronPlayBtn" disabled>Play</button>
            </div>
            <audio id="pronAudio" controls style="display:none;"></audio>
            <div id="pronFeedback"></div>
        `;
        let pronRecorder, pronChunks, pronBlob = null;
        const startB = document.getElementById("pronStartBtn"), stopB = document.getElementById("pronStopBtn"), playB = document.getElementById("pronPlayBtn"), pronAudio = document.getElementById("pronAudio"), pronFb = document.getElementById("pronFeedback");
        startB.onclick = async () => {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                pronRecorder = new MediaRecorder(stream);
                pronChunks = [];
                pronRecorder.ondataavailable = e => pronChunks.push(e.data);
                pronRecorder.onstop = () => {
                    pronBlob = new Blob(pronChunks, { type: "audio/webm" });
                    const url = URL.createObjectURL(pronBlob);
                    pronAudio.src = url;
                    pronAudio.style.display = "block";
                    playB.disabled = false;
                    pronFb.innerHTML = "Ready. Submit when done.";
                    stream.getTracks().forEach(t=>t.stop());
                };
                pronRecorder.start();
                startB.disabled = true; stopB.disabled = false; playB.disabled = true;
                pronFb.innerHTML = "Recording...";
            } catch(e) { pronFb.innerHTML = "Microphone access needed."; }
        };
        stopB.onclick = () => { if(pronRecorder && pronRecorder.state !== "inactive") { pronRecorder.stop(); startB.disabled = false; stopB.disabled = true; } };
        playB.onclick = () => { if(pronAudio.src) pronAudio.play(); };
        window.pronBlob = () => pronBlob;
    }

    function renderWritingPanel() {
        const container = document.getElementById("writingContainer");
        container.innerHTML = `
            <p><strong>Topic:</strong> ${writingTask.topic}</p>
            <p>${writingTask.prompt}</p>
            <textarea id="writingAnswer" rows="6" placeholder="Write your answer here..."></textarea>
        `;
        document.getElementById("writingAnswer").addEventListener("input", saveProgress);
    }

    function renderFeedbackPanel() {
        const container = document.getElementById("feedbackContainer");
        if (!allFeedback.length) { container.innerHTML = "<div>No feedback yet.</div>"; return; }
        let html = "";
        allFeedback.forEach(fb => {
            html += `<div class="teacher-comment"><strong>${fb.segment} · ${fb.timestamp.slice(0,16)}</strong><br>${fb.comment}</div>`;
        });
        container.innerHTML = html;
    }

    async function submitVocab() {
        if (!checkDeadline("vocabulary")) return;
        const name = document.getElementById("studentName").value.trim();
        if (!name) { alert("Enter name"); return; }
        const answers = vocabData.map((item, i) => ({ word: item.word, answer: document.querySelector(`.vocab-input[data-idx='${i}']`).value.trim() }));
        await sendData("vocabulary", { answers });
    }
    async function submitGrammar() {
        if (!checkDeadline("grammar")) return;
        const answer = document.getElementById("grammarAnswer").value.trim();
        await sendData("grammar", { answer });
    }
    async function submitSpeaking() {
        if (!checkDeadline("speaking")) return;
        if (!audioBlob) { alert("Record first."); return; }
        const name = document.getElementById("studentName").value.trim();
        if (!name) { alert("Enter name"); return; }
        const formData = new FormData();
        formData.append("segment", "speaking");
        formData.append("student_name", name);
        formData.append("speaking_app", document.getElementById("randomAppName").innerText);
        formData.append("audio", audioBlob, "speaking.webm");
        const res = await fetch("/api/submit-audio", { method: "POST", body: formData });
        if (res.ok) alert("Speaking submitted");
        else alert("Error");
    }
    async function submitReading() {
        if (!checkDeadline("reading")) return;
        const answers = [];
        document.querySelectorAll(".reading-question").forEach((q, idx) => {
            const selected = q.querySelector(".option.selected");
            const textVal = q.querySelector(".reading-input")?.value || "";
            answers.push({ questionIndex: idx, answer: selected ? selected.dataset.opt : textVal });
        });
        await sendData("reading", { answers });
    }
    async function submitPronunciation() {
        if (!checkDeadline("pronunciation")) return;
        const pronBlob = window.pronBlob && window.pronBlob();
        if (!pronBlob) { alert("Record pronunciation first."); return; }
        const name = document.getElementById("studentName").value.trim();
        if (!name) { alert("Enter name"); return; }
        const formData = new FormData();
        formData.append("segment", "pronunciation");
        formData.append("student_name", name);
        formData.append("pronunciation_word", pronunciationTask.word);
        formData.append("audio", pronBlob, "pronunciation.webm");
        const res = await fetch("/api/submit-audio", { method: "POST", body: formData });
        if (res.ok) alert("Pronunciation submitted");
        else alert("Error");
    }
    async function submitWriting() {
        if (!checkDeadline("writing")) return;
        const text = document.getElementById("writingAnswer")?.value.trim() || "";
        await sendData("writing", { text });
    }
    async function sendData(segment, payload) {
        const name = document.getElementById("studentName").value.trim();
        if (!name) return;
        const res = await fetch("/api/submit", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ student_name: name, segment, payload })
        });
        if (res.ok) alert(`${segment} submitted`);
        else alert("Error");
    }
    function checkDeadline(segment) {
        if (deadlines[segment] && new Date(deadlines[segment]) < new Date()) {
            alert(`Deadline for ${segment} has passed.`);
            return false;
        }
        return true;
    }
    function saveProgress() {
        const name = document.getElementById("studentName").value.trim();
        if (!name) return;
        const grammarAns = document.getElementById("grammarAnswer")?.value || "";
        const writingAns = document.getElementById("writingAnswer")?.value || "";
        const readingAnswers = [];
        document.querySelectorAll(".reading-question").forEach((q, idx) => {
            const selected = q.querySelector(".option.selected");
            const textVal = q.querySelector(".reading-input")?.value || "";
            readingAnswers.push({ idx, selected: selected?.dataset.opt, text: textVal });
        });
        const progress = { vocabAnswers, grammarAns, writingAns, readingAnswers, vocabAttempts, timestamp: Date.now() };
        localStorage.setItem(`hw_progress_${name}`, JSON.stringify(progress));
    }
    function loadProgress() {
        const name = document.getElementById("studentName").value.trim();
        if (!name) return;
        const saved = localStorage.getItem(`hw_progress_${name}`);
        if (saved) {
            const prog = JSON.parse(saved);
            if (prog.vocabAnswers) vocabAnswers = prog.vocabAnswers;
            if (prog.grammarAns) document.getElementById("grammarAnswer") && (document.getElementById("grammarAnswer").value = prog.grammarAns);
            if (prog.writingAns) document.getElementById("writingAnswer") && (document.getElementById("writingAnswer").value = prog.writingAns);
        }
    }
    document.getElementById("studentName").addEventListener("input", () => { loadProgress(); setInterval(saveProgress, 3000); });
    fetchData();
</script>
</body>
</html>
"""

# ------------------- Админ-панель (управление всеми разделами) -------------------
ADMIN_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>EngNest Admin</title>
    <style>
        body { font-family: system-ui; background: #0f172a; color: #e2e8f0; padding: 2rem; }
        h1, h2 { color: #facc15; }
        .card { background: #1e293b; padding: 1rem; border-radius: 1rem; margin-bottom: 2rem; }
        input, textarea, select { background: #0f172a; border: 1px solid #3b82f6; border-radius: 0.5rem; padding: 0.3rem; color: white; width: 100%; margin-bottom: 0.5rem; }
        button { background: #3b82f6; border: none; padding: 0.3rem 1rem; border-radius: 2rem; cursor: pointer; margin-top: 0.5rem; }
        table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
        th, td { border: 1px solid #334155; padding: 0.4rem; text-align: left; vertical-align: top; }
        .delete-btn { background: #ef4444; margin-left: 0.5rem; }
    </style>
</head>
<body>
    <h1>EngNest Admin Dashboard</h1>
    <p><a href="/admin/logout">Logout</a></p>

    <div class="card">
        <h2>1. Vocabulary (words & definitions)</h2>
        <form method="post" action="/admin/save-vocab">
            <div id="vocab-list">
                {% for item in vocab %}
                <div style="border-bottom:1px solid #334155; margin-bottom:0.5rem; padding-bottom:0.5rem;">
                    <input type="text" name="word" value="{{ item.word }}" placeholder="Word" style="width:30%; display:inline-block;">
                    <input type="text" name="definition" value="{{ item.definition }}" placeholder="Definition" style="width:65%; display:inline-block;">
                    <button type="button" onclick="this.parentElement.remove()">Remove</button>
                </div>
                {% endfor %}
            </div>
            <button type="button" onclick="addVocab()">Add word</button>
            <button type="submit">Save Vocabulary</button>
        </form>
    </div>

    <div class="card">
        <h2>2. Grammar (task description)</h2>
        <form method="post" action="/admin/save-grammar">
            <textarea name="grammar_task" rows="5">{{ grammar.task }}</textarea>
            <button type="submit">Save Grammar Task</button>
        </form>
    </div>

    <div class="card">
        <h2>3. Speaking (list of apps, random one shown)</h2>
        <form method="post" action="/admin/save-speaking">
            <input type="text" name="apps" value="{{ speaking|join(', ') }}" placeholder="Comma-separated list of apps">
            <button type="submit">Save Apps</button>
        </form>
    </div>

    <div class="card">
        <h2>4. Reading (text and questions)</h2>
        <form method="post" action="/admin/save-reading">
            <textarea name="reading_text" rows="4" placeholder="Text for reading...">{{ reading.text }}</textarea>
            <div id="questions">
                {% for q in reading.questions %}
                <div style="border:1px solid #334155; margin:1rem 0; padding:0.5rem;">
                    <input type="text" name="question_text" value="{{ q.text }}" placeholder="Question text">
                    <input type="text" name="question_options" value="{{ q.options|join(',') }}" placeholder="Options (comma separated, leave empty for text input)">
                    <button type="button" onclick="this.parentElement.remove()">Remove</button>
                </div>
                {% endfor %}
            </div>
            <button type="button" onclick="addQuestion()">Add Question</button>
            <button type="submit">Save Reading</button>
        </form>
    </div>

    <div class="card">
        <h2>5. Listening (upload audio files)</h2>
        <form method="post" action="/admin/upload-listening" enctype="multipart/form-data">
            <input type="file" name="audio" accept="audio/*">
            <button type="submit">Upload Audio</button>
        </form>
        <ul>
        {% for f in listening %}
            <li>{{ f }} <a href="/admin/delete-listening/{{ f }}" onclick="return confirm('Delete?')" style="color:#f87171;">Delete</a></li>
        {% endfor %}
        </ul>
    </div>

    <div class="card">
        <h2>6. Pronunciation (word/phrase to record)</h2>
        <form method="post" action="/admin/save-pronunciation">
            <input type="text" name="pronunciation_word" value="{{ pronunciation.word }}" placeholder="Word or phrase">
            <button type="submit">Set Pronunciation Task</button>
        </form>
    </div>

    <div class="card">
        <h2>7. Writing (topic and instructions)</h2>
        <form method="post" action="/admin/save-writing">
            <input type="text" name="writing_topic" value="{{ writing.topic }}" placeholder="Topic">
            <textarea name="writing_prompt" rows="3" placeholder="Instructions / prompt">{{ writing.prompt }}</textarea>
            <button type="submit">Set Writing Task</button>
        </form>
    </div>

    <div class="card">
        <h2>8. Deadlines (optional)</h2>
        <form method="post" action="/admin/set-deadlines">
            <input type="datetime-local" name="deadline_vocabulary" value="{{ deadlines.get('vocabulary', '') }}">
            <input type="datetime-local" name="deadline_grammar" value="{{ deadlines.get('grammar', '') }}">
            <input type="datetime-local" name="deadline_speaking" value="{{ deadlines.get('speaking', '') }}">
            <input type="datetime-local" name="deadline_reading" value="{{ deadlines.get('reading', '') }}">
            <input type="datetime-local" name="deadline_listening" value="{{ deadlines.get('listening', '') }}">
            <input type="datetime-local" name="deadline_pronunciation" value="{{ deadlines.get('pronunciation', '') }}">
            <input type="datetime-local" name="deadline_writing" value="{{ deadlines.get('writing', '') }}">
            <button type="submit">Save Deadlines</button>
        </form>
    </div>

    <div class="card">
        <h2>Student Answers & Feedback</h2>
        <div style="overflow-x:auto;">
        <table>
            <tr><th>Time</th><th>Student</th><th>Segment</th><th>Details</th><th>Audio</th><th>Comment</th></tr>
            {% for a in answers %}
            <tr>
                <td>{{ a.timestamp[:16] }}</td>
                <td>{{ a.student_name }}</td>
                <td>{{ a.segment }}</td>
                <td>
                    {% if a.segment == 'vocabulary' %}
                        {% for i in range(vocab|length) %}
                            {{ a.get('vocab_word_'+i|string, '') }} → {{ a.get('vocab_answer_'+i|string, '') }}<br>
                        {% endfor %}
                    {% elif a.segment == 'grammar' %}{{ a.grammar_answer }}
                    {% elif a.segment == 'speaking' %}App: {{ a.speaking_app }}
                    {% elif a.segment == 'reading' %}{{ a.reading_answers }}
                    {% elif a.segment == 'writing' %}{{ a.writing_text }}
                    {% elif a.segment == 'pronunciation' %}Word: {{ a.pronunciation_word }}
                    {% endif %}
                </td>
                <td>{% if a.audio_file %}<a href="/uploads/{{ a.audio_file }}">Play</a>{% endif %}</td>
                <td>
                    <form method="post" action="/admin/add-feedback">
                        <input type="hidden" name="answer_id" value="{{ loop.index0 }}">
                        <input type="text" name="comment" value="{{ a.teacher_comment|default('') }}" style="width:150px;">
                        <button type="submit">Save</button>
                    </form>
                </td>
            </tr>
            {% endfor %}
        </table>
        </div>
    </div>

    <script>
        function addVocab() {
            const div = document.createElement('div');
            div.style.borderBottom = "1px solid #334155";
            div.style.marginBottom = "0.5rem";
            div.style.paddingBottom = "0.5rem";
            div.innerHTML = '<input type="text" name="word" placeholder="Word" style="width:30%;"> <input type="text" name="definition" placeholder="Definition" style="width:65%;"> <button type="button" onclick="this.parentElement.remove()">Remove</button>';
            document.getElementById('vocab-list').appendChild(div);
        }
        function addQuestion() {
            const div = document.createElement('div');
            div.style.border = "1px solid #334155";
            div.style.margin = "1rem 0";
            div.style.padding = "0.5rem";
            div.innerHTML = `<input type="text" name="question_text" placeholder="Question text"><input type="text" name="question_options" placeholder="Options (comma)"><button type="button" onclick="this.parentElement.remove()">Remove</button>`;
            document.getElementById('questions').appendChild(div);
        }
    </script>
</body>
</html>
"""

# ------------------- Flask routes -------------------
@app.route("/")
def student():
    return render_template_string(STUDENT_PAGE)

@app.route("/api/student-data")
def student_data():
    return jsonify({
        "deadlines": load_json(DEADLINES_FILE),
        "vocab": load_json(VOCAB_FILE),
        "grammar": load_json(GRAMMAR_FILE),
        "speaking": load_json(SPEAKING_FILE),
        "reading": load_json(READING_FILE),
        "listening": load_json(LISTENING_FILES_FILE),
        "pronunciation": load_json(PRONUNCIATION_FILE),
        "writing": load_json(WRITING_FILE),
        "feedback": load_json(FEEDBACK_FILE)
    })

@app.route("/api/submit", methods=["POST"])
def api_submit():
    data = request.json
    student = data.get("student_name")
    segment = data.get("segment")
    payload = data.get("payload")
    answers = load_json(ANSWERS_FILE)
    new_entry = {"timestamp": datetime.now().isoformat(), "student_name": student, "segment": segment, "teacher_comment": ""}
    if segment == "vocabulary":
        for i, ans in enumerate(payload.get("answers", [])):
            new_entry[f"vocab_word_{i}"] = ans["word"]
            new_entry[f"vocab_answer_{i}"] = ans["answer"]
    elif segment == "grammar":
        new_entry["grammar_answer"] = payload.get("answer", "")
    elif segment == "reading":
        new_entry["reading_answers"] = json.dumps(payload.get("answers", []))
    elif segment == "writing":
        new_entry["writing_text"] = payload.get("text", "")
    answers.append(new_entry)
    save_json(ANSWERS_FILE, answers)
    return jsonify({"status": "ok"})

@app.route("/api/submit-audio", methods=["POST"])
def submit_audio():
    if "audio" not in request.files:
        return "No audio", 400
    file = request.files["audio"]
    student = request.form.get("student_name")
    segment = request.form.get("segment")
    if not student or not segment:
        return "Missing data", 400
    filename = secure_filename(f"{student}_{segment}_{datetime.now().timestamp()}.webm")
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    answers = load_json(ANSWERS_FILE)
    new_entry = {
        "timestamp": datetime.now().isoformat(),
        "student_name": student,
        "segment": segment,
        "audio_file": filename,
        "teacher_comment": ""
    }
    if segment == "speaking":
        new_entry["speaking_app"] = request.form.get("speaking_app")
    elif segment == "pronunciation":
        new_entry["pronunciation_word"] = request.form.get("pronunciation_word")
    answers.append(new_entry)
    save_json(ANSWERS_FILE, answers)
    return jsonify({"status": "ok"})

# Admin routes
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            return "Wrong password", 403
    if session.get("admin"):
        return redirect(url_for("admin_dashboard"))
    return '''
        <form method="post">
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Login</button>
        </form>
    '''

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin"): return redirect(url_for("admin"))
    return render_template_string(ADMIN_TEMPLATE,
        answers=load_json(ANSWERS_FILE),
        vocab=load_json(VOCAB_FILE),
        grammar=load_json(GRAMMAR_FILE),
        speaking=load_json(SPEAKING_FILE),
        reading=load_json(READING_FILE),
        listening=load_json(LISTENING_FILES_FILE),
        pronunciation=load_json(PRONUNCIATION_FILE),
        writing=load_json(WRITING_FILE),
        deadlines=load_json(DEADLINES_FILE)
    )

@app.route("/admin/save-vocab", methods=["POST"])
def save_vocab_route():
    if not session.get("admin"): return redirect(url_for("admin"))
    words = request.form.getlist("word")
    defs = request.form.getlist("definition")
    vocab = [{"word": w.strip(), "definition": d.strip()} for w, d in zip(words, defs) if w.strip()]
    save_json(VOCAB_FILE, vocab)
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/save-grammar", methods=["POST"])
def save_grammar_route():
    if not session.get("admin"): return redirect(url_for("admin"))
    task = request.form.get("grammar_task", "")
    save_json(GRAMMAR_FILE, {"task": task})
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/save-speaking", methods=["POST"])
def save_speaking_route():
    if not session.get("admin"): return redirect(url_for("admin"))
    apps = [a.strip() for a in request.form.get("apps", "").split(",") if a.strip()]
    save_json(SPEAKING_FILE, apps if apps else ["Kaspi.kz", "Wildberries"])
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/save-reading", methods=["POST"])
def save_reading_route():
    if not session.get("admin"): return redirect(url_for("admin"))
    text = request.form.get("reading_text", "")
    q_texts = request.form.getlist("question_text")
    q_opts = request.form.getlist("question_options")
    questions = []
    for qt, opts in zip(q_texts, q_opts):
        if qt.strip():
            options = [o.strip() for o in opts.split(",") if o.strip()] if opts.strip() else []
            questions.append({"text": qt.strip(), "options": options})
    save_json(READING_FILE, {"text": text, "questions": questions})
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/upload-listening", methods=["POST"])
def upload_listening():
    if not session.get("admin"): return redirect(url_for("admin"))
    if "audio" not in request.files: return redirect(url_for("admin_dashboard"))
    file = request.files["audio"]
    if file.filename:
        filename = secure_filename(file.filename)
        file.save(os.path.join("data/listening", filename))
        files = load_json(LISTENING_FILES_FILE)
        if filename not in files:
            files.append(filename)
            save_json(LISTENING_FILES_FILE, files)
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete-listening/<filename>")
def delete_listening(filename):
    if not session.get("admin"): return redirect(url_for("admin"))
    filepath = os.path.join("data/listening", filename)
    if os.path.exists(filepath): os.remove(filepath)
    files = load_json(LISTENING_FILES_FILE)
    if filename in files: files.remove(filename)
    save_json(LISTENING_FILES_FILE, files)
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/save-pronunciation", methods=["POST"])
def save_pronunciation():
    if not session.get("admin"): return redirect(url_for("admin"))
    word = request.form.get("pronunciation_word", "")
    save_json(PRONUNCIATION_FILE, {"word": word, "phrase": word})
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/save-writing", methods=["POST"])
def save_writing_route():
    if not session.get("admin"): return redirect(url_for("admin"))
    topic = request.form.get("writing_topic", "")
    prompt = request.form.get("writing_prompt", "")
    save_json(WRITING_FILE, {"topic": topic, "prompt": prompt})
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/set-deadlines", methods=["POST"])
def set_deadlines():
    if not session.get("admin"): return redirect(url_for("admin"))
    deadlines = {k: request.form.get(k, "") for k in ["deadline_vocabulary", "deadline_grammar", "deadline_speaking", "deadline_reading", "deadline_listening", "deadline_pronunciation", "deadline_writing"]}
    clean = {k.replace("deadline_", ""): v for k, v in deadlines.items() if v}
    save_json(DEADLINES_FILE, clean)
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/add-feedback", methods=["POST"])
def add_feedback():
    if not session.get("admin"): return redirect(url_for("admin"))
    answer_id = int(request.form.get("answer_id"))
    comment = request.form.get("comment", "")
    answers = load_json(ANSWERS_FILE)
    if 0 <= answer_id < len(answers):
        answers[answer_id]["teacher_comment"] = comment
        save_json(ANSWERS_FILE, answers)
        feedback = load_json(FEEDBACK_FILE)
        feedback.append({
            "timestamp": datetime.now().isoformat(),
            "student": answers[answer_id]["student_name"],
            "segment": answers[answer_id]["segment"],
            "comment": comment
        })
        save_json(FEEDBACK_FILE, feedback)
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin"))

@app.route("/uploads/listening/<filename>")
def listening_file(filename):
    return send_from_directory("data/listening", filename)

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    if not session.get("admin"):
        return "Unauthorized", 401
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)