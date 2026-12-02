"""Inicia el servidor FastAPI de Gideon con Uvicorn en el puerto 8000."""

import sys
import uvicorn

def print_banner(host: str, port: int) -> None:
    banner = f"""
================================================================================
          GIDEON - SERVIDOR DE MOTOR DE BÚSQUEDA
================================================================================
  * Estado:               En línea y escuchando conexiones
  * Host configurado:     {host} (todas las interfaces de red)
  * Puerto:               {port}
  
  * Acceso Local:         http://localhost:{port}
                          http://127.0.0.1:{port}
  * Documentación API:    http://localhost:{port}/docs
  * Estado del Servicio:  http://localhost:{port}/api/status

  ----------------------------------------------------------------------------
  CONEXIÓN CON TÚNEL REMOTO (NGROK):
     En otra terminal, ejecuta el siguiente comando para exponer el buscador:
     
     > ngrok http {port}
     
     Copia el enlace público 'https://xxxx.ngrok-free.app' para compartirlo.
================================================================================
Presiona [Ctrl + C] para detener el servidor.
"""
    print(banner)

def main():
    host = "0.0.0.0"
    port = 8000

    print_banner(host, port)

    try:
        uvicorn.run(
            "aplicacion.servidor:app",
            host=host,
            port=port,
            reload=False,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n[!] Servidor detenido por el usuario.")
        sys.exit(0)

if __name__ == "__main__":
    main()
