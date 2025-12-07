const tg_web = window.Telegram.WebApp;
const maxFlips = 1;
let flipCount = 0;
let flippedCardId = null;

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.card').forEach(card => {
    card.onclick = function() {
      if (
        !card.classList.contains('flipped') &&
        !card.classList.contains('disabled') &&
        flipCount < maxFlips
      ) {
        flipCount++;
        card.classList.add('flipped');
        flippedCardId = card.dataset.id;

        document.querySelector('.card-container').classList.add('cards-hidden');
        document.querySelector('.header-bar').classList.add('hide-header');

        showSelectedCard(
          card.querySelector('.card-back img').getAttribute('src'),
          card.parentElement.querySelector('.card-title').textContent
        );
      }
    };
  });
});

function showSelectedCard(cardImg, cardTitle) {
  let centerDiv = document.querySelector('.selected-view');
  if (!centerDiv) {
    centerDiv = document.createElement('div');
    centerDiv.className = 'selected-view';
    document.body.appendChild(centerDiv);
  }
  centerDiv.style.display = 'flex';
  centerDiv.innerHTML = `
  <div class="card-with-title">
    <div class="card selected-center">
      <div class="card-inner" style="transform: rotateY(180deg);">
        <div class="card-back">
          <img src="${cardImg}" alt="">
        </div>
      </div>
    </div>
    <div class="card-title show-title">– ${cardTitle} –</div>
    <button class="compatibility-btn" id="compatibility-btn">Совместимость</button>
  </div>
  `;
  centerDiv.style.opacity = "0";
  setTimeout(() => { centerDiv.style.opacity = "1"; }, 60);

  const compatibilityBtn = centerDiv.querySelector('#compatibility-btn');
  compatibilityBtn.onclick = () => {
    if (tg_web && typeof tg_web.sendData === "function") {
      tg_web.sendData(JSON.stringify({
        action: "compatibility_selected",
        card: flippedCardId,
      }));
      tg_web.close();
    }
  };
}
