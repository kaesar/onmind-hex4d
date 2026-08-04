(() => {
  const items = [1, 2, 3, 4, 5];
  const sum = items.reduce((acc, n) => acc + n, 0);
  return JSON.stringify({ count: items.length, sum });
})();
