(function () {
  const filter = { vendorId: 0x4653, productId: 0x0001, usagePage: 0xff60, usage: 0x61 };
  function timePacket(date) {
    const packet = new Uint8Array(32);
    packet.set([0x07, 0x00, 0x01, date.getHours(), date.getMinutes(), date.getSeconds()]);
    return packet;
  }
  function unsupportedMessage(hid) {
    return hid ? '' : 'WebHID no está disponible aquí. Usa Chrome o Edge; Safari y Firefox no son compatibles. Si abriste un archivo local, prueba la página publicada por HTTPS.';
  }
  function matches(device) {
    return device.vendorId === filter.vendorId && device.productId === filter.productId &&
      device.collections.some(c => c.usagePage === filter.usagePage && c.usage === filter.usage);
  }
  function create(hid, update) {
    let device = null, timer = null, opening = false, choosing = false, sending = false, generation = 0, unsupported = false, lastReport = null;
    let status = unsupportedMessage(hid) || 'Todavía no hay un teclado conectado.';
    function show(message) { status = message; update(message, opening || choosing, !!device); }
    function stop() { clearTimeout(timer); timer = null; generation++; sending = false; lastReport = null; if (device) device.removeEventListener('inputreport', receive); device = null; }
    function receive(event) {
      if (event.device !== device || event.reportId !== 0 || !event.data.byteLength) return;
      const data = event.data;
      if (data.getUint8(0) === 0xff) {
        unsupported = true;
        clearTimeout(timer); timer = null;
        show('El firmware del teclado no soporta datos del computador.');
      } else if (!unsupported && lastReport && data.byteLength === lastReport.length && lastReport.every((byte, i) => data.getUint8(i) === byte)) {
        show('Conectado: el teclado está recibiendo la hora');
      }
    }
    async function send() {
      if (!device || sending || unsupported) return;
      const current = device, token = generation;
      sending = true;
      try {
        lastReport = timePacket(new Date());
        await current.sendReport(0, lastReport);
        if (device !== current || token !== generation || unsupported) return;
        // Align refreshes to wall-clock five-second boundaries, including each minute.
        timer = setTimeout(send, 5000 - Date.now() % 5000);
      } catch (_) {
        if (device === current && token === generation) { stop(); show('No se pudo enviar la hora. Vuelve a conectar el teclado.'); }
      } finally { if (token === generation) sending = false; }
    }
    async function open(candidate) {
      if (!candidate || opening || device) return;
      opening = true; show('Conectando al teclado…');
      try {
        if (!candidate.opened) await candidate.open();
        device = candidate; unsupported = false; generation++;
        device.addEventListener('inputreport', receive);
        show('Esperando respuesta del teclado…');
        await send();
      } catch (_) { stop(); show('No se pudo abrir el teclado. Cierra otras aplicaciones que lo estén usando e inténtalo de nuevo.'); }
      finally { opening = false; update(status, opening || choosing, !!device); }
    }
    async function reconnect() {
      if (!hid || opening || device) return;
      try { const devices = await hid.getDevices(); await open(devices.find(matches)); }
      catch (_) { show('No se pudo buscar el teclado autorizado. Intenta conectarlo de nuevo.'); }
    }
    async function choose() {
      if (!hid || opening || choosing || device) return;
      choosing = true; show('Selecciona tu teclado en el navegador…');
      try {
        // Call requestDevice directly from the button gesture, before any await.
        const devices = await hid.requestDevice({ filters: [filter] });
        choosing = false;
        if (devices.length) await open(devices.find(matches));
        else show('No seleccionaste un teclado. Inténtalo de nuevo cuando quieras.');
      } catch (_) { show('No se pudo seleccionar el teclado. Revisa los permisos e inténtalo de nuevo.'); }
      finally { choosing = false; update(status, opening, !!device); }
    }
    if (hid) {
      hid.addEventListener('disconnect', event => { if (event.device === device) { stop(); show('Teclado desconectado. Vuelve a enchufarlo o conéctalo de nuevo.'); } });
      hid.addEventListener('connect', () => { reconnect(); });
      document.addEventListener('visibilitychange', () => { if (!document.hidden && device && !unsupported) { clearTimeout(timer); send(); } });
      reconnect();
    }
    return { choose, getStatus: () => status, isBusy: () => opening || choosing, isConnected: () => !!device };
  }
  window.CorneHid = { timePacket, unsupportedMessage, create };
})();
