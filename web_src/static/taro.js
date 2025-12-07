const tg_web = window.Telegram.WebApp;
const maxFlips = 1; // Одна карта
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
        const cardImg = card.querySelector('.card-back img').getAttribute('src');
        const cardTitle = card.parentElement.querySelector('.card-title').textContent;

        // Прячем все карты и плашки
        document.querySelector('.card-container').classList.add('cards-hidden');
        document.querySelector('.header-bar').classList.add('hide-header');

        // Показать выбранную карту по центру сразу открытой!
        showSelectedCard(cardImg, cardTitle);
      }
    };
  });
});

function showSelectedCard(cardImg, cardTitle) {
    console.log("cardImg: ", cardImg);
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
      <button class="continue-btn">Продолжить</button>
    </div>
  `;
  centerDiv.style.opacity = "0";
  setTimeout(() => { centerDiv.style.opacity = "1"; }, 60);

  // Кнопка "Продолжить"
  const btn = centerDiv.querySelector('.continue-btn');
  btn.onclick = () => {
    if (tg_web && typeof tg_web.sendData === "function") {
      tg_web.sendData(JSON.stringify({card: flippedCardId}));
      tg_web.close();
    }
  };
}
