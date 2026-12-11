// Подключается в <head> синхронно, чтобы не было «вспышки» светлой темы.
(function () {
  try {
    var saved = localStorage.getItem("theme");
    var dark = saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    if (dark) document.documentElement.classList.add("dark");
  } catch (e) { /* localStorage недоступен — остаёмся в светлой теме */ }
})();
