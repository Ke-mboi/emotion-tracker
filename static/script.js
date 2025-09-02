const form = document.getElementById("journalForm");
const input = document.getElementById("journalInput");
const resultDiv = document.getElementById("result");

// Chart.js setup
let emotionChart = new Chart(document.getElementById("emotionChart"), {
  type: "bar",
  data: {
    labels: [],
    datasets: [{
      label: "Emotion Score (%)",
      data: [],
      backgroundColor: "rgba(75,192,192,0.6)"
    }]
  },
  options: {
    scales: {
      y: { beginAtZero: true, max: 100 }
    }
  }
});

let trendChart = new Chart(document.getElementById("trendChart"), {
  type: "line",
  data: {
    labels: [],
    datasets: [{
      label: "Confidence (%)",
      data: [],
      borderColor: "blue",
      fill: false
    }]
  },
  options: {
    scales: {
      y: { beginAtZero: true, max: 100 }
    }
  }
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();

  if (!text) {
    alert("Please enter some text.");
    return;
  }

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text })
    });

    const data = await res.json();

    resultDiv.textContent = `Dominant Emotion: ${data.dominant} (${data.confidence}%)`;

    // Update bar chart with scores
    if (data.scores && data.scores.length > 0) {
      emotionChart.data.labels = data.scores.map(s => s.label);
      emotionChart.data.datasets[0].data = data.scores.map(s => (s.score * 100).toFixed(2));
      emotionChart.update();
    }

    // Fetch and update trend chart
    const historyRes = await fetch("/history");
    const historyData = await historyRes.json();

    trendChart.data.labels = historyData.map(h =>
      new Date(h.created_at).toLocaleString()
    );
    trendChart.data.datasets[0].data = historyData.map(h => h.confidence);
    trendChart.update();

    input.value = "";
  } catch (err) {
    console.error("Error analyzing text:", err);
    resultDiv.textContent = "Something went wrong. Please try again.";
  }
});
