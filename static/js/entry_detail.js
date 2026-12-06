document.querySelectorAll('[data-song-metadata]').forEach(async function (card) {
  try {
    const response = await fetch(card.dataset.songMetadata);
    if (!response.ok) return;

    const metadata = await response.json();
    const title = card.querySelector('[data-song-title]');
    if (title && typeof metadata.title === 'string' && metadata.title.trim()) {
      title.textContent = metadata.title;
    }

    if (typeof metadata.thumbnail_url !== 'string' || !metadata.thumbnail_url.startsWith('https://')) return;
    const cover = new Image();
    cover.className = 'music-card__cover';
    cover.alt = '';
    cover.addEventListener('load', function () {
      card.querySelector('.music-card__icon').append(cover);
    }, { once: true });
    cover.src = metadata.thumbnail_url;
  } catch {
    // The card already has a fallback title and icon.
  }
});
