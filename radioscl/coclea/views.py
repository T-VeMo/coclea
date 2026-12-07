from django.shortcuts import render
from django.http import JsonResponse
from .models import EstacionRadio, MensajeMuro
from django.core.cache import cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import time


ESPERA_SEGUNDOS = 10

def obtener_ip(request):
    return request.META.get("HTTP_X_REAL_IP") or request.META.get("REMOTE_ADDR", "")


def home(request):
    estaciones = EstacionRadio.objects.all()
    mensajes = MensajeMuro.objects.order_by('-fecha')[:50]
    return render(request, "home.html", {"estaciones": estaciones, "mensajes": mensajes})

def mini_player(request):
    estaciones = EstacionRadio.objects.all()
    return render(request, "mini_player.html", {"estaciones": estaciones})

def emisoras_json(request):
    emisoras = EstacionRadio.objects.all()
    data = [
        {
            "artist": emisora.nombre,
            "title": emisora.dial,
            "url": emisora.stream_url
        }
        for emisora in emisoras
    ]
    return JsonResponse(data, safe=False)


def publicar_mensaje(request):
    if request.method == "POST":
        clave = f"muro: {obtener_ip(request)}"
        if cache.get(clave):
            return JsonResponse({"error": f"Espera {ESPERA_SEGUNDOS} segundos entre mensajes"}, status=429)
        nombre = request.POST.get("nombre", "").strip()
        mensaje = request.POST.get("mensaje", "").strip()

        if not nombre or not mensaje:
            return JsonResponse({"error": "Campos vacios"}, status=400)
        
        if len(nombre) > 30 or len(mensaje) > 500:
            return JsonResponse({"error": "Texto demasiado largo"}, status=400)
        
        msg = MensajeMuro.objects.create(
            nombre=nombre, 
            mensaje=mensaje
            )
        cache.set(clave, True, ESPERA_SEGUNDOS)
        
        return JsonResponse({
            "nombre": msg.nombre,
            "mensaje": msg.mensaje,
            "fecha": msg.fecha.isoformat()
        })
    return JsonResponse({"error": "Metodo no permitido"}, status=405)

def obtener_mensajes(request):
    mensajes = MensajeMuro.objects.order_by('-fecha')[:50]
    data = [
        {
            "nombre": m.nombre,
            "mensaje": m.mensaje,
            "fecha": m.fecha.isoformat()
        }
        for m in mensajes
    ]
    return JsonResponse(data, safe=False)


# --- Oyentes en vivo ---

OYENTES_CLAVE ="oyentes"
OYENTES_VENCE = 70
MAX_POR_IP = 5

def contar_oyentes(oyentes):
    escuchando = sum(1 for _, _, sonando in oyentes.values() if sonando)
    return {"conectados": len(oyentes), "escuchando": escuchando}

@csrf_exempt
@require_POST
def latido(request):
    visitante = request.POST.get("id", "")[:40]
    if not visitante:
        return JsonResponse({"error": "Falta id"}, status=400)

    ip = obtener_ip(request)
    clave = f"{ip}:{visitante}"
    ahora = time.time()

    oyentes = cache.get(OYENTES_CLAVE, {})
    oyentes = {k: v for k, v in oyentes.items() if ahora - v[0] < OYENTES_VENCE}

    if request.POST.get("salir") == "1":
        oyentes.pop(clave, None)
    else:
        misma_ip = sum(1 for _, ip_v, _ in oyentes.values() if ip_v == ip)
        if clave in oyentes or misma_ip < MAX_POR_IP:
            oyentes[clave] = (ahora, ip, request.POST.get("escuchando") == "1")

    cache.set(OYENTES_CLAVE, oyentes, OYENTES_VENCE)
    return JsonResponse(contar_oyentes(oyentes))
