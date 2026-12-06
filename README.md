# Sistema de Reserva de Quadra Esportiva

Protótipo desenvolvido para o Projeto Integrado Interdisciplinar (ADS). O sistema substitui a planilha
de um local com 2 quadras: cadastra clientes, mostra os horários livres e registra reservas sem deixar
que dois jogos caiam no mesmo horário.

## Tecnologias

- Python 3 + Flask
- SQLite (o arquivo `reservas.db` é criado sozinho na primeira execução)
- HTML e CSS

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

Abra http://127.0.0.1:5000 e entre com **usuário `atendente`** e **senha `quadra123`**.

## Testes

```bash
python -m unittest discover -s tests -v
```

## Funcionalidades

| Funcionalidade | Requisitos |
| --- | --- |
| Login do atendente | RNF02 |
| Cadastro de clientes (locatário e participantes), sem telefone repetido | RF01, RF02 |
| Consulta de horários livres por data | RF03 |
| Reserva de quadra com cálculo de valor e sinal, sem horário sobreposto | RF04, RF05, RF06 |
| Lista de participantes e conferência na chegada | RF07, RF08 |
| Cancelamento com sinal retido | RF09 |
| Reservas do dia | RF10 |

## Estrutura

```
app.py          rotas e telas
regras.py       regras de preço, sinal e horários livres
db.py           conexão e criação do banco
schema.sql      tabelas e trigger que impede reserva sobreposta
templates/      telas (HTML)
static/         estilo (CSS)
tests/          casos de teste automatizados
```
