const matchCut = document.querySelector("[data-match-cut]");
if (matchCut) {
  const stage = matchCut.querySelector(".match-cut-stage img");
  const label = matchCut.querySelector("[data-stage-label]");
  const controls = matchCut.querySelector("[data-match-cut-controls]");
  const voting = matchCut.querySelector("[data-match-cut-voting]");
  const status = matchCut.querySelector("[data-vote-status]");
  const answer = matchCut.querySelector("details");
  const voteButtons = [...voting.querySelectorAll("[data-vote]")];
  const source = new URLSearchParams(location.search).get("utm_source") ?? "direct";
  const voterKey = "vemo-match-cut-voter";
  const voteKey = "vemo-match-cut-choice";
  const interval = 3000;
  const transform = (offset) => `translateX(${offset}%) scale(1.32)`;
  let voter = crypto.randomUUID();
  let animation;
  let cutTimer;
  let previousChoice;

  try {
    voter = localStorage.getItem(voterKey) ?? voter;
    localStorage.setItem(voterKey, voter);
    previousChoice = localStorage.getItem(voteKey);
  } catch {
    // The current visit can still submit a vote when browser storage is unavailable.
  }

  function showVote(choice, counts) {
    for (const button of voteButtons) {
      button.disabled = true;
      button.setAttribute("aria-pressed", String(button.dataset.vote === choice));
    }
    const selected = choice === "tie" ? matchCut.dataset.tie : choice.toUpperCase();
    status.textContent = matchCut.dataset.recorded + " · " + selected;
    if (counts) {
      status.textContent += ` · ${matchCut.dataset.counts} A ${counts.a} / B ${counts.b} / ${matchCut.dataset.tie} ${counts.tie}`;
    }
  }

  controls.hidden = false;
  voting.hidden = false;
  if (["a", "b", "tie"].includes(previousChoice)) {
    showVote(previousChoice);
    fetch("/api/journal/match-cut/vote").then((response) => response.json()).then(({counts}) => {
      if (counts) showVote(previousChoice, counts);
    }).catch(() => {});
  }

  for (const button of controls.querySelectorAll("[data-play]")) {
    button.addEventListener("click", () => {
      const choice = button.dataset.play;
      animation?.cancel();
      clearTimeout(cutTimer);
      label.textContent = matchCut.dataset.reference;
      animation = stage.animate([{transform: transform(-8)}, {transform: transform(0)}], {
        duration: interval, fill: "forwards",
      });
      cutTimer = setTimeout(() => {
        animation.cancel();
        label.textContent = choice;
        animation = stage.animate([{transform: transform(0)}, {transform: transform(choice === "A" ? -8 : 8)}], {
          duration: interval, fill: "forwards",
        });
      }, interval);
    });
  }

  for (const button of voteButtons) {
    button.addEventListener("click", async () => {
      for (const candidate of voteButtons) candidate.disabled = true;
      try {
        const response = await fetch("/api/journal/match-cut/vote", {
          method: "POST",
          headers: {"content-type": "application/json"},
          body: JSON.stringify({voter, choice: button.dataset.vote, source}),
        });
        if (!response.ok) throw new Error("Vote request failed");
        const {choice, counts} = await response.json();
        showVote(choice, counts);
        answer.open = true;
        try { localStorage.setItem(voteKey, choice); } catch {}
      } catch {
        status.textContent = matchCut.dataset.unavailable;
        for (const candidate of voteButtons) candidate.disabled = false;
      }
    });
  }
}
