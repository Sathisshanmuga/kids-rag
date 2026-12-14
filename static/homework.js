let problems = [];
let index = 0;

async function loadProblems() {
  const response = await fetch("/api/homework");
  const data = await response.json();
  problems = data.problems;
  render();
}

function render() {
  const problem = problems[index];
  document.getElementById("progress").innerText =
    "Problem " + (index + 1) + " of " + problems.length;
  document.getElementById("title").innerText = problem.title;
  document.getElementById("question").innerText = problem.question;
  document.getElementById("answer").value = "";
  document.getElementById("feedback").innerText = "";
  document.getElementById("feedback").className = "";
  document.getElementById("prevBtn").disabled = index === 0;
  document.getElementById("nextBtn").disabled = index === problems.length - 1;
}

function move(step) {
  index += step;
  render();
}

async function checkAnswer() {
  const button = document.getElementById("checkBtn");
  const feedback = document.getElementById("feedback");
  button.disabled = true;
  feedback.innerText = "Checking...";
  try {
    const response = await fetch("/api/homework/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        problem_id: problems[index].id,
        answer: document.getElementById("answer").value,
      }),
    });
    const data = await response.json();
    feedback.innerText = data.feedback;
    feedback.className = data.feedback.startsWith("CORRECT")
      ? "correct"
      : "not-yet";
  } finally {
    button.disabled = false;
  }
}

document.getElementById("answer").addEventListener("keydown", (event) => {
  if (event.key === "Enter") checkAnswer();
});

loadProblems();