import logging
import contextvars
from fastapi import Request

ip_context = contextvars.ContextVar('client_ip', default='System')

def set_client_ip(ip_address: str):
    ip_context.set(ip_address)

def get_client_ip_from_request(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    
    client_host = request.client.host if request.client else "Unknown"
    
    if client_host.startswith("172."):
        try:
            import socket
            hostname = socket.gethostname()
            host_ip = socket.gethostbyname(hostname)
            return f"Host-{host_ip}"
        except:
            return f"{client_host} (Docker-Internal)"
    
    return client_host

class IPFormatter(logging.Formatter):
    def format(self, record):
        # Context'ten IP'yi al
        record.client_ip = ip_context.get()
        return super().format(record)

LOG_FORMAT = "%(asctime)s - %(client_ip)s - %(name)s - %(levelname)s - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

formatter = IPFormatter(LOG_FORMAT, DATE_FORMAT)

file_handler = logging.FileHandler("/var/log/sohbet-botu/app.log")
file_handler.setFormatter(formatter)

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

logging.basicConfig(
    level=logging.INFO,
    handlers=[file_handler, console_handler]
)

def get_logger_with_ip(name: str):
    return logging.getLogger(name)

def debug_ip_info(request):
    logger = logging.getLogger("debug")
    
    debug_info = {
        "client_host": request.client.host if request.client else None,
        "x_forwarded_for": request.headers.get("X-Forwarded-For"),
        "x_real_ip": request.headers.get("X-Real-IP"), 
        "x_client_ip": request.headers.get("X-Client-IP"),
        "cf_connecting_ip": request.headers.get("CF-Connecting-IP"),
        "user_agent": request.headers.get("User-Agent"),
        "host": request.headers.get("Host")
    }
    
    logger.info("=== DEBUG IP INFO START ===")
    logger.info(f"Client Host: {debug_info['client_host']}")
    logger.info(f"X-Forwarded-For: {debug_info['x_forwarded_for']}")
    logger.info(f"X-Real-IP: {debug_info['x_real_ip']}")
    logger.info(f"X-Client-IP: {debug_info['x_client_ip']}")
    logger.info(f"CF-Connecting-IP: {debug_info['cf_connecting_ip']}")
    logger.info(f"Host: {debug_info['host']}")
    logger.info(f"User-Agent: {debug_info['user_agent'][:100]}...")
    
    all_headers = {k: v for k, v in request.headers.items() if 'ip' in k.lower() or 'forward' in k.lower() or 'real' in k.lower()}
    if all_headers:
        logger.info(f"IP Related Headers: {all_headers}")
    
    logger.info("=== DEBUG IP INFO END ===")
    
    return debug_info

#Bu kod, gelen tüm isteklerin IP bilgisin alır ve loglara ekler. IP, tarih/saat, log seviyesi ve mesajla birlikte loglanır.