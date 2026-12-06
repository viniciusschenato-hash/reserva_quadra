"""Casos de teste automatizados (Fase 5). Rodar com:  python -m unittest -v"""
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE"] = _tmp.name

import regras            # noqa: E402
from app import app      # noqa: E402

DIA_UTIL = "2030-01-08"   # uma terça-feira no futuro


class TestSistema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.c = app.test_client()
        cls.c.post("/login", data={"login": "atendente", "senha": "quadra123"})

    def cadastrar(self, nome, telefone, endereco="Rua A, 10"):
        return self.c.post("/clientes", data={"nome": nome, "telefone": telefone, "endereco": endereco},
                           follow_redirects=True).get_data(as_text=True)

    def test_ct01_cadastro_valido(self):
        html = self.cadastrar("Ana Souza", "(11) 91111-1111")
        self.assertIn("cadastrado com sucesso", html)
        self.assertIn("(11) 91111-1111", html)

    def test_ct02_cadastro_sem_nome(self):
        html = self.cadastrar("", "(11) 92222-2222")
        self.assertIn("Informe o nome completo.", html)
        self.assertNotIn("(11) 92222-2222</td>", html)

    def test_ct03_telefone_duplicado(self):
        self.cadastrar("Bruno Lima", "(11) 93333-3333")
        html = self.cadastrar("Bruno L.", "11 93333-3333")
        self.assertIn("Já existe um cliente cadastrado com esse telefone.", html)

    def test_ct04_reserva_e_horario_ocupado(self):
        self.cadastrar("Carla Dias", "(11) 94444-4444")
        html = self.c.post("/reservas/nova", data={"data": DIA_UTIL, "quadra_id": 1, "hora": 18,
                                                   "cliente_id": 1}, follow_redirects=True).get_data(as_text=True)
        self.assertIn("Reserva registrada", html)
        # 19h começa dentro da reserva das 18h às 20h na mesma quadra
        html = self.c.post("/reservas/nova", data={"data": DIA_UTIL, "quadra_id": 1, "hora": 19,
                                                   "cliente_id": 1}, follow_redirects=True).get_data(as_text=True)
        self.assertIn("Esse horário já está ocupado nesta quadra", html)
        # a outra quadra continua livre no mesmo horário
        html = self.c.post("/reservas/nova", data={"data": DIA_UTIL, "quadra_id": 2, "hora": 19,
                                                   "cliente_id": 1}, follow_redirects=True).get_data(as_text=True)
        self.assertIn("Reserva registrada", html)

    def test_ct05_valor_que_cruza_as_16h(self):
        terca = date(2030, 1, 8)
        self.assertEqual(regras.calcular_valor(terca, 15), 120.0)   # 50 + 70
        self.assertEqual(regras.calcular_valor(terca, 8), 100.0)
        self.assertEqual(regras.calcular_valor(date(2030, 1, 12), 10), 160.0)   # sábado
        self.assertEqual(regras.calcular_sinal(120.0), 12.0)

    def test_ct06_reserva_sem_locatario(self):
        html = self.c.post("/reservas/nova", data={"data": DIA_UTIL, "quadra_id": 2, "hora": 8},
                           follow_redirects=True).get_data(as_text=True)
        self.assertIn("Selecione o locatário", html)

    def test_ct07_acesso_sem_login(self):
        anonimo = app.test_client()
        resp = anonimo.get("/clientes")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
