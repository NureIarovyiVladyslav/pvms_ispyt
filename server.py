import asyncio

BOARD_SIZE = 100
QUEUE_SIZE = 50
WIN_LENGTH = 5

class TicTacToeServer:
    def __init__(self):
        # Ініціалізація дошки 100x100
        self.board = [['.' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        # Черга на 50 запитів
        self.queue = asyncio.Queue(maxsize=QUEUE_SIZE)
        self.clients = set()
        self.winner = None

    def check_win(self, x, y, symbol):
        # Перевірка 5 символів підряд у 4 напрямках
        directions = [(1, 0), (0, 1), (1, 1), (1, -1)]
        for dx, dy in directions:
            count = 1
            # Вперед по напрямку
            nx, ny = x + dx, y + dy
            while 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and self.board[nx][ny] == symbol:
                count += 1
                nx += dx
                ny += dy
            # Назад по напрямку
            nx, ny = x - dx, y - dy
            while 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and self.board[nx][ny] == symbol:
                count += 1
                nx -= dx
                ny -= dy
            
            if count >= WIN_LENGTH:
                return True
        return False

    async def process_queue(self):
        # Фонове завдання для послідовного розбирання черги запитів
        while True:
            move = await self.queue.get()
            if self.winner:
                self.queue.task_done()
                continue
            
            x, y, symbol, writer = move
            if self.board[x][y] == '.':
                self.board[x][y] = symbol
                print(f"Хід прийнято: {symbol} на ({x}, {y})")
                
                # Перевірка перемоги після зробленого ходу
                if self.check_win(x, y, symbol):
                    self.winner = symbol
                    print(f"Переможець - {symbol}!")
                    await self.broadcast(f"WINNER:{symbol}\n")
                else:
                    await self.broadcast(f"UPDATE:{symbol}:{x}:{y}\n")
            else:
                writer.write(b"ERROR:Cell already taken\n")
                await writer.drain()
            
            self.queue.task_done()

    async def broadcast(self, message):
        for w in list(self.clients):
            try:
                w.write(message.encode())
                await w.drain()
            except Exception:
                self.clients.remove(w)

    async def handle_client(self, reader, writer):
        self.clients.add(writer)
        addr = writer.get_extra_info('peername')
        print(f"Підключено клієнта: {addr}")
        
        try:
            while True:
                data = await reader.readline()
                if not data:
                    break
                
                msg = data.decode().strip()
                if not msg:
                    continue
                
                if self.winner:
                    writer.write(b"ERROR:Game is already over\n")
                    await writer.drain()
                    continue

                # Очікується формат: "X 10 15"
                parts = msg.split()
                if len(parts) == 3:
                    symbol, x_str, y_str = parts
                    if symbol not in ('X', '0', 'O'):
                        writer.write(b"ERROR:Invalid symbol\n")
                        await writer.drain()
                        continue
                    if symbol == 'O': symbol = '0'
                    try:
                        x, y = int(x_str), int(y_str)
                        if 0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE:
                            if self.queue.full():
                                writer.write(b"ERROR:Queue is full, try later\n")
                            else:
                                # Додаємо в чергу
                                await self.queue.put((x, y, symbol, writer))
                        else:
                            writer.write(b"ERROR:Coordinates out of bounds\n")
                    except ValueError:
                        writer.write(b"ERROR:Invalid coordinates\n")
                else:
                     writer.write(b"ERROR:Invalid format (use: X 10 15)\n")
                await writer.drain()
        except asyncio.CancelledError:
            pass
        finally:
            print(f"Відключено: {addr}")
            if writer in self.clients:
                self.clients.remove(writer)
            writer.close()

    async def start(self, host='127.0.0.1', port=8888):
        # asyncio.start_server використовує неблокуючі сокети (non-blocking) під капотом
        server = await asyncio.start_server(self.handle_client, host, port)
        addr = server.sockets[0].getsockname()
        print(f"Сервер запущено на {addr}")

        # Запускаємо асинхронну обробку черги
        asyncio.create_task(self.process_queue())

        async with server:
            await server.serve_forever()

if __name__ == "__main__":
    t_server = TicTacToeServer()
    asyncio.run(t_server.start())
