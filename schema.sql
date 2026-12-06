-- Banco de dados do Sistema de Reserva de Quadra Esportiva (SQLite)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuario (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT    NOT NULL,
    login       TEXT    NOT NULL UNIQUE,
    senha_hash  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS cliente (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT    NOT NULL,
    telefone    TEXT    NOT NULL UNIQUE,          -- RF02 / RNF04: sem telefone repetido
    endereco    TEXT    NOT NULL,
    criado_em   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS quadra (
    id          INTEGER PRIMARY KEY,
    nome        TEXT    NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS reserva (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    quadra_id    INTEGER NOT NULL REFERENCES quadra(id),
    cliente_id   INTEGER NOT NULL REFERENCES cliente(id),   -- locatário
    data         TEXT    NOT NULL,                            -- AAAA-MM-DD
    hora_inicio  INTEGER NOT NULL CHECK (hora_inicio BETWEEN 8 AND 22),   -- RN03
    hora_fim     INTEGER NOT NULL CHECK (hora_fim = hora_inicio + 2),     -- RN03: 120 min
    valor        REAL    NOT NULL,
    sinal        REAL    NOT NULL,
    status       TEXT    NOT NULL DEFAULT 'PENDENTE'
                 CHECK (status IN ('PENDENTE', 'CONFIRMADA', 'CANCELADA')),
    criado_em    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS participante_reserva (
    reserva_id  INTEGER NOT NULL REFERENCES reserva(id),
    cliente_id  INTEGER NOT NULL REFERENCES cliente(id),
    presente    INTEGER NOT NULL DEFAULT 0 CHECK (presente IN (0, 1)),
    PRIMARY KEY (reserva_id, cliente_id)
);

-- RN04 / RNF04: o próprio banco barra duas reservas que se cruzam na mesma quadra.
-- Como toda reserva dura 2h e começa em hora cheia, há conflito quando os inícios
-- estão a menos de 2 horas um do outro.
CREATE TRIGGER IF NOT EXISTS impede_sobreposicao
BEFORE INSERT ON reserva
WHEN EXISTS (
    SELECT 1 FROM reserva r
     WHERE r.quadra_id = NEW.quadra_id
       AND r.data      = NEW.data
       AND r.status   <> 'CANCELADA'
       AND abs(r.hora_inicio - NEW.hora_inicio) < 2
)
BEGIN
    SELECT RAISE(ABORT, 'HORARIO_OCUPADO');
END;

INSERT OR IGNORE INTO quadra (id, nome) VALUES (1, 'Quadra 1'), (2, 'Quadra 2');   -- RN01
