/* Geolocation helper - fills lat/lon fields */
function getLocation() {
  if (!navigator.geolocation) {
    alert('Geolocation is not supported by your browser.');
    return;
  }
  navigator.geolocation.getCurrentPosition(
    pos => {
      const lat = document.getElementById('lat');
      const lon = document.getElementById('lon');
      if (lat) lat.value = pos.coords.latitude.toFixed(6);
      if (lon) lon.value = pos.coords.longitude.toFixed(6);
      const status = document.getElementById('geoStatus');
      if (status) {
        status.textContent = `✅ Location captured (${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)})`;
        status.className = 'small text-success mt-1';
      }
    },
    err => {
      alert('Could not get location: ' + err.message + '\nPlease enter coordinates manually.');
    },
    { enableHighAccuracy: true, timeout: 10000 }
  );
}
