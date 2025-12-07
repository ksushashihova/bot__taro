from asyncio import AbstractEventLoop

import aiohttp

EventLoop = AbstractEventLoop
class HTTPClinet:
    def __init__(self, token: str, loop: EventLoop = None, version: str="v1",):
        self._client = aiohttp.ClientSession(
            base_url=f"https://api.tuna.am/{version}/",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            },
            loop=loop
        )

class TunaClient(HTTPClinet):
    def __init__(self, token: str, loop: EventLoop = None):
        super().__init__(token, loop)
        self.active_tunnels = []

    async def fetch_tunnels(self):
        async with self._client.get("tunnels") as resp:
            data = await resp.json()
        print('Данные от Tuna:', data)    
        self.active_tunnels = data
        # print('Получены следующий данные от Tuna: ', data)
        
    def get_public_url(self, host_name: str = None, port=8000) -> list:
        urls = [
            tunnel["public_url"]
            for tunnel in self.active_tunnels
            if tunnel.get("public_url") and tunnel.get("forwards_to")[-4:] == str(port)
        ]
        
        if host_name and urls:
            for url in urls:
                if host_name in url:
                    break
        elif urls:
            url = urls[0]
            return url
        
        raise Exception("Доступных адресов нет")