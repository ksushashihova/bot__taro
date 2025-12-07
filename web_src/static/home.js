document.addEventListener("DOMContentLoaded", () => {
  // === Интро-видео, звук и старт ===
  const intro = document.getElementById("intro");
  const introVideo = document.getElementById("introVideo");
  const startBtn = document.getElementById("startBtn");
  const soundBtn = document.getElementById("soundBtn");
  const scene =
    document.getElementById("scene") || document.querySelector(".scene");

  // Автоплей превью (без звука)
  if (introVideo) {
    introVideo.muted = true;
    introVideo.loop = true;
    // свойство DOM для iOS:
    introVideo.playsInline = true;
    introVideo.play().catch(() => {});
  }

  // Переключатель звука (🔇/🔊)
  if (soundBtn && introVideo) {
    const updateSoundUI = () => {
      const on = !introVideo.muted;
      soundBtn.classList.toggle("on", on);
      soundBtn.setAttribute("aria-pressed", String(on));
      soundBtn.textContent = on ? "🔊 Звук включён" : "🔇 Включить звук";
    };

    updateSoundUI();

    soundBtn.addEventListener("click", async () => {
      introVideo.muted = !introVideo.muted;
      updateSoundUI();
      try {
        await introVideo.play();
      } catch (e) {}
    });
  }

  // Кнопка "Старт": скрыть интро, показать сцену
  startBtn?.addEventListener("click", () => {
    try {
      introVideo?.pause();
    } catch (e) {}
    intro?.classList.add("hidden");
    scene?.classList.remove("hidden");
    // если нужна инициализация игры — вызови тут (например, window.startGame?.())
  });
  // === /Интро ===

  // === Логика игры (как у тебя было) ===
  const ball = document.querySelector(".magic-ball-btn");
  const cats = document.querySelectorAll(".cat-btn");
  const finalBg = document.querySelector(".final-bg");
  const winLabel = document.querySelector(".win-label");
  const continueBtn = document.getElementById("continue-cat-btn");
  const tg_web = window.Telegram?.WebApp;

  // Шар — запуск игры
  ball?.addEventListener("click", () => {
    ball.src = "/data/ball_red.png";
    cats.forEach((cat) => cat.classList.remove("hidden"));
  });

  // Коты — поиск
  cats.forEach((cat) => {
    cat.addEventListener("click", function () {
      if (!cat.classList.contains("found")) {
        cat.src = "/data/cat_pink.png";
        cat.classList.add("found");

        if ([...cats].every((c) => c.classList.contains("found"))) {
          document.querySelector(".main-bg")?.classList.add("hidden");
          finalBg?.classList.remove("hidden");
          winLabel?.classList.remove("hidden");
          continueBtn?.classList.remove("hidden");
          cats.forEach((c) => c.remove());
          ball?.remove();
        }
      }
    });
  });

  // Кнопка "продолжить"
  continueBtn &&
    (continueBtn.onclick = () => {
      if (tg_web && typeof tg_web.sendData === "function") {
        tg_web.sendData(JSON.stringify({ action: "go_start" }));
      }
    });
});
