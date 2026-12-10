'use strict';
(() => {
  const choice = document.getElementById('transfer-point');
  function displayRecord() {
    const record = choice.selectedOptions[0].dataset;
    for (const key of ['action', 'status', 'error']) {
      document.getElementById('point-' + key).textContent = record[key];
    }
  }
  choice.addEventListener('change', displayRecord);
  window.addEventListener('pageshow', displayRecord);
  displayRecord();
})();
