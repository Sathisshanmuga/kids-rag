document.getElementById("q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") ask();
});

async function ask() {
  const btn = document.getElementById("askBtn");
  const answerEl = document.getElementById("answer");
  const sourcesEl = document.getElementById("sources");
  const question = document.getElementById("q").value;
  if (!question.trim()) return;
  btn.disabled = true;
  answerEl.innerText = "Thinking...";
  sourcesEl.innerText = "";
  const res = await fetch("/api/ask", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({question})
  });
  const data = await res.json();
  answerEl.innerText = data.answer;
  const best = data.sources[0];
  const isSolved = data.answer.startsWith("Not from your notes");
  sourcesEl.innerText = (!isSolved && best)
    ? "From your notes: " + best.source + " > " + best.heading
    : "";
  btn.disabled = false;
}

function clearAll() {
  document.getElementById("q").value = "";
  document.getElementById("answer").innerText = "";
  document.getElementById("sources").innerText = "";
  document.getElementById("q").focus();
}