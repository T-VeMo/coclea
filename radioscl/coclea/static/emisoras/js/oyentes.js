(function () {
    const INTERVALO = 30000; // cada 30 segundos

    // Id anónimo por navegador (compartido entre pestañas, así una persona cuenta una vez)
    let id = localStorage.getItem("oyenteId");
    if (!id) {
        id = Math.random().toString(36).slice(2) + Date.now().toString(36);
        localStorage.setItem("oyenteId", id);
    }

    const etiqueta = document.getElementById("oyentes");
    let temporizador = null;

    function estaSonando() {
        const w = window.webampInstancia;
        return !!w && w.getMediaStatus() === "PLAYING";
    }

    function mostrar(datos) {
        if (!etiqueta) return;
        const e = datos.escuchando, c = datos.conectados;
        etiqueta.textContent = `🎧 ${e} ${e === 1 ? "persona escuchando" : "personas escuchando"} · ${c} en Cóclea`;
    }

    function latido() {
        const datos = new FormData();
        datos.append("id", id);
        datos.append("escuchando", estaSonando() ? "1" : "0");
        fetch("/latido/", { method: "POST", body: datos })
            .then(r => r.json())
            .then(mostrar)
            .catch(() => {});
    }

    function iniciar() {
        if (temporizador) return;
        latido();
        temporizador = setInterval(latido, INTERVALO);
    }

    function detener() {
        clearInterval(temporizador);
        temporizador = null;
    }

    // Si la pestaña se oculta pero la radio suena, sigue contando
    document.addEventListener("visibilitychange", () => {
        if (document.hidden && !estaSonando()) detener();
        else iniciar();
    });

    // Al cerrar la pestaña, avisa para descontarse al tiro
    window.addEventListener("pagehide", () => {
        const datos = new FormData();
        datos.append("id", id);
        datos.append("salir", "1");
        navigator.sendBeacon("/latido/", datos);
    });

    // Actualiza apenas empieza a sonar una radio
    document.addEventListener("DOMContentLoaded", () => {
        const revisar = setInterval(() => {
            const w = window.webampInstancia;
            if (!w) return;
            clearInterval(revisar);
            w.onTrackDidChange(() => latido());
        }, 500);
    });

    iniciar();
})();