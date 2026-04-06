import asyncio
import sys

async def tcp_client():
    try:
        reader, writer = await asyncio.open_connection('127.0.0.1', 8888)
    except ConnectionRefusedError:
        print("Сервер не відповідає. Спершу запустіть server.py.")
        return

    print("Підключено до сервера.")
    print("Вводьте ходи у форматі: СИМВОЛ X Y")
    print("Наприклад: X 10 15 або 0 10 16")
    print("Для виходу введіть 'quit'.\n> ", end="", flush=True)

    async def read_from_server():
        try:
            while True:
                data = await reader.readline()
                if not data:
                    print("\nСервер закрив з'єднання.")
                    break
                print(f"\n[Відповідь сервера]: {data.decode().strip()}\n> ", end="", flush=True)
        except asyncio.CancelledError:
            pass

    read_task = asyncio.create_task(read_from_server())

    loop = asyncio.get_running_loop()
    try:
        while True:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            line = line.strip()
            if line.lower() == 'quit':
                break
            if line:
                writer.write(f"{line}\n".encode())
                await writer.drain()
    except asyncio.CancelledError:
        pass
    finally:
        read_task.cancel()
        writer.close()
        try:
            await writer.wait_closed()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(tcp_client())
