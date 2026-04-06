from prometheus_client import start_http_server, Counter, Gauge
import time
import threading

alerts_sent = Counter("guarddog_alerts_sent_total", "Total alerts sent to SIEM", ['severity'])
active_watches = Gauge("guarddog_active_watches", "Number of active destination watches")

def start_metrics_server(port=9101):
    start_http_server(port)

def metrics_background(port=9101):
    start_metrics_server(port)
    while True:
        time.sleep(5)

if __name__ == "__main__":
    t = threading.Thread(target=metrics_background, args=(9101,), daemon=True)
    t.start()
    while True:
        time.sleep(60)