import socket
import threading
import time
import logging
from nacos import NacosClient
from app.config.server import NACOS_CONFIG
from app.config.server import SERVER_CONFIG


class NacosService:
    def __init__(self):
        self.nacos_client = None
        self.init_nacos_client()

    def init_nacos_client(self):
        try:
            self.nacos_client = NacosClient(
                server_addresses=NACOS_CONFIG.get("address"),
                username=NACOS_CONFIG.get("username"),
                password=NACOS_CONFIG.get("password"),
                namespace=NACOS_CONFIG.get("namespace"),
            )
            logging.info("Nacos客户端初始化成功")
        except Exception as e:
            logging.error(f"Nacos客户端初始化失败: {e}")
            self.nacos_client = None

    @staticmethod
    def get_local_ipv4():
        try:
            # 创建一个 UDP 套接字
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # 连接到一个公共的 DNS 服务器（如 Google 的 8.8.8.8）
            s.connect(("8.8.8.8", 80))
            # 获取本机的 IPv4 地址
            local_ipv4 = s.getsockname()[0]
            s.close()
            return local_ipv4
        except Exception as e:
            logging.error(f"Error fetching local IPv4: {e}", extra={"context": {"error": str(e)}})
            return None

    def register_service(self):
        """
        注册服务到 Nacos 并启动心跳
        """
        if self.nacos_client is None:
            raise Exception("Nacos客户端未初始化")

        try:
            self.nacos_client.add_naming_instance(
                service_name=SERVER_CONFIG.get("server_name"),
                ip=SERVER_CONFIG.get("server_ip"),
                port=SERVER_CONFIG.get("server_port"),
                cluster_name="DEFAULT",
                group_name=SERVER_CONFIG.get("nacos_group"),
                metadata=SERVER_CONFIG.get("metadata"),
            )
            logging.info(f"Service {SERVER_CONFIG.get('server_name')} registered successfully with metadata: {SERVER_CONFIG.get('metadata')}")
        except Exception as e:
            logging.error(f"Error registering service to Nacos: {e}")

        # 启动心跳线程
        self.start_heartbeat()

    def send_heartbeat(self):
        logging.info("Heartbeat thread started.", extra={"context": {"service": SERVER_CONFIG.get("service_name")}})
        while True:
            # try:
            self.nacos_client.send_heartbeat(
                service_name=SERVER_CONFIG.get("server_name"),
                ip=SERVER_CONFIG.get("server_ip"),
                port=SERVER_CONFIG.get("server_port"),
                group_name=SERVER_CONFIG.get("nacos_group"),
                metadata=SERVER_CONFIG.get("metadata"),
            )
            
            logging.info(f"Heartbeat sent successfully for service {SERVER_CONFIG.get('service_name')}.", extra={"context": {"service": SERVER_CONFIG.get('service_name')}})
            # except Exception as e:
            #     logging.error(f"Failed to send heartbeat: {e}", extra={"context": {"error": str(e)}})
            time.sleep(10)

    def start_heartbeat(self):
        thread = threading.Thread(target=self.send_heartbeat)
        thread.daemon = True  # 设置为守护线程，随主程序退出
        thread.start()
        logging.info("Heartbeat thread initialized and started.", extra={"context": {"service": SERVER_CONFIG.get('service_name')}})