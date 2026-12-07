from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from decimal import Decimal, InvalidOperation
import json

PRECOS = {'suco': Decimal('5.00'), 'salgado': Decimal('6.50'), 'bolo': Decimal('4.00')}


def simular(dados):
    if not isinstance(dados, dict):
        return 400, {'mensagem': 'DADOS INVALIDOS', 'saldo_restante': None}
    item = dados.get('item')
    if not isinstance(item, str) or item not in PRECOS:
        return 404, {'mensagem': 'ITEM NAO EXISTE', 'saldo_restante': None}
    try:
        saldo = Decimal(str(dados['saldo']))
        if not saldo.is_finite() or saldo < 0 or saldo > Decimal('1000000'):
            raise ValueError()
        if saldo != saldo.quantize(Decimal('0.01')):
            raise ValueError()
    except (KeyError, InvalidOperation, ValueError):
        return 400, {'mensagem': 'SALDO INVALIDO', 'saldo_restante': None}
    preco = PRECOS[item]
    if saldo > preco:
        return 200, {'mensagem': 'COMPRA APROVADA', 'saldo_restante': float(saldo - preco)}
    return 422, {'mensagem': 'SALDO INSUFICIENTE', 'saldo_restante': None}


class Handler(BaseHTTPRequestHandler):
    def enviar_json(self, status, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path == '/':
            corpo = Path(__file__).with_name('index.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == '/api/produtos':
            self.enviar_json(200, [{'item': item, 'preco': float(preco)} for item, preco in PRECOS.items()])
        else:
            self.enviar_json(404, {'mensagem': 'ROTA NAO EXISTE'})

    def do_POST(self):
        if self.path != '/api/compras/simular':
            return self.enviar_json(404, {'mensagem': 'ROTA NAO EXISTE'})
        try:
            tamanho = int(self.headers.get('Content-Length', '0'))
            if not 0 < tamanho <= 10000:
                raise ValueError()
            dados = json.loads(self.rfile.read(tamanho))
        except (ValueError, UnicodeError):
            return self.enviar_json(400, {'mensagem': 'JSON INVALIDO', 'saldo_restante': None})
        status, resposta = simular(dados)
        self.enviar_json(status, resposta)


if __name__ == '__main__':
    servidor = ThreadingHTTPServer(('127.0.0.1', 8000), Handler)
    print('Cantina em http://127.0.0.1:8000/ | Ctrl+C para parar', flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
