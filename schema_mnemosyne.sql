PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS EVALUER;
DROP TABLE IF EXISTS INSCRIPTION;
DROP TABLE IF EXISTS COMPETENCE;
DROP TABLE IF EXISTS RYTHME;
DROP TABLE IF EXISTS DECISION;
DROP TABLE IF EXISTS ETAT;
DROP TABLE IF EXISTS SEMESTRE_INSTANCE;
DROP TABLE IF EXISTS FORMATION;
DROP TABLE IF EXISTS DEPARTEMENT;
DROP TABLE IF EXISTS ETUDIANT;
DROP TABLE IF EXISTS scenarios;

CREATE TABLE DEPARTEMENT (
    id_departement INTEGER PRIMARY KEY,
    acronyme       TEXT NOT NULL
);

CREATE TABLE FORMATION (
    id_formation   INTEGER PRIMARY KEY,
    id_departement INTEGER NOT NULL,
    acronyme       TEXT,
    titre          TEXT,
    annee_but      INTEGER,
    FOREIGN KEY (id_departement) REFERENCES DEPARTEMENT(id_departement),
    CHECK (annee_but IS NULL OR annee_but IN (1, 2, 3))
);

CREATE TABLE SEMESTRE_INSTANCE (
    id_formsemestre INTEGER PRIMARY KEY,
    id_formation    INTEGER NOT NULL,
    numero_semestre INTEGER NOT NULL,
    annee_scolaire  INTEGER NOT NULL,
    date            TEXT,
    FOREIGN KEY (id_formation) REFERENCES FORMATION(id_formation),
    CHECK (numero_semestre IN (-1, 1, 2, 3, 4, 5, 6))
);

CREATE TABLE ETUDIANT (
    id_etudiant   INTEGER PRIMARY KEY AUTOINCREMENT,
    etudid_scodoc TEXT UNIQUE NOT NULL,
    code_nip      TEXT,
    code_ine      TEXT
);

CREATE TABLE DECISION (
    id_decision INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT UNIQUE NOT NULL,
    libelle     TEXT
);

CREATE TABLE ETAT (
    id_etat INTEGER PRIMARY KEY AUTOINCREMENT,
    code    TEXT UNIQUE NOT NULL,
    libelle TEXT
);

CREATE TABLE RYTHME (
    id_rythme INTEGER PRIMARY KEY AUTOINCREMENT,
    acronyme  TEXT UNIQUE NOT NULL,
    nom       TEXT
);

CREATE TABLE COMPETENCE (
    id_competence INTEGER PRIMARY KEY AUTOINCREMENT,
    code_orebut   TEXT UNIQUE,
    nom           TEXT NOT NULL,
    acronyme      TEXT
);

CREATE TABLE INSCRIPTION (
    id_inscription      INTEGER PRIMARY KEY AUTOINCREMENT,
    id_etudiant         INTEGER NOT NULL,
    id_formsemestre     INTEGER NOT NULL,
    annee_universitaire TEXT,
    id_decision         INTEGER,
    id_decision_sem     INTEGER,
    id_etat             INTEGER,
    id_rythme           INTEGER,
    UNIQUE (id_etudiant, id_formsemestre),
    FOREIGN KEY (id_etudiant)     REFERENCES ETUDIANT(id_etudiant),
    FOREIGN KEY (id_formsemestre) REFERENCES SEMESTRE_INSTANCE(id_formsemestre),
    FOREIGN KEY (id_decision)     REFERENCES DECISION(id_decision),
    FOREIGN KEY (id_decision_sem) REFERENCES DECISION(id_decision),
    FOREIGN KEY (id_etat)         REFERENCES ETAT(id_etat),
    FOREIGN KEY (id_rythme)       REFERENCES RYTHME(id_rythme)
);

CREATE TABLE EVALUER (
    id_inscription INTEGER NOT NULL,
    id_competence  INTEGER NOT NULL,
    moyenne        REAL,
    PRIMARY KEY (id_inscription, id_competence),
    FOREIGN KEY (id_inscription) REFERENCES INSCRIPTION(id_inscription),
    FOREIGN KEY (id_competence)  REFERENCES COMPETENCE(id_competence)
);

CREATE INDEX IF NOT EXISTS idx_formation_dept       ON FORMATION(id_departement);
CREATE INDEX IF NOT EXISTS idx_semestre_formation   ON SEMESTRE_INSTANCE(id_formation);
CREATE INDEX IF NOT EXISTS idx_inscription_etudiant ON INSCRIPTION(id_etudiant);
CREATE INDEX IF NOT EXISTS idx_inscription_semestre ON INSCRIPTION(id_formsemestre);
CREATE INDEX IF NOT EXISTS idx_inscription_decision ON INSCRIPTION(id_decision);
CREATE INDEX IF NOT EXISTS idx_evaluer_competence   ON EVALUER(id_competence);

CREATE TABLE IF NOT EXISTS scenario (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    formation     TEXT NOT NULL,
    annee         TEXT NOT NULL,
    niveau_source TEXT NOT NULL,
    destination   TEXT NOT NULL,
    decision      TEXT NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS utilisateur (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT UNIQUE NOT NULL,
    password   TEXT NOT NULL,
    role       TEXT DEFAULT 'admin',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO DECISION (code, libelle) VALUES
    ('ADM',     'Admis'),
    ('ADSUP',   'Admis (admission supérieure / compensation)'),
    ('ADJ',     'Admis par le jury'),
    ('ADJR',    'Admis par le jury (réserve)'),
    ('PASD',    'Passage avec dette (PASD)'),
    ('PAS1NCI', 'Passage, 1 niveau de compétence insuffisant'),
    ('RED',     'Redoublement'),
    ('NAR',     'Non admis, réorientation'),
    ('ABAN',    'Abandon'),
    ('ABL',     'Abandon'),
    ('DEM',     'Démission'),
    ('DEF',     'Défaillant'),
    ('AJ',      'Ajourné'),
    ('CMP',     'Compensé'),
    ('ATT',     'En attente de décision'),
    ('ATJ',     'En attente (jury)'),
    ('ATB',     'En attente (bloc)'),
    ('RAT',     'Rattrapage');

INSERT OR IGNORE INTO ETAT (code, libelle) VALUES
    ('I',   'Inscrit'),
    ('D',   'Démissionnaire'),
    ('DEF', 'Défaillant');

INSERT OR IGNORE INTO RYTHME (acronyme, nom) VALUES
    ('FI',    'Formation Initiale'),
    ('FAP',   'Formation en Apprentissage (FA)'),
    ('FC',    'Formation Continue'),
    ('CPRO',  'Contrat de Professionnalisation'),
    ('EXT',   'Formation Externe'),
    ('LIC',   'Licence / Autre'),
    ('OTHER', 'Autre');

DROP VIEW IF EXISTS PARCOURS;
CREATE VIEW PARCOURS AS
SELECT  et.etudid_scodoc            AS id_etudiant,
        i.id_formsemestre           AS id_formsemestre,
        da.code                     AS decision_annee,
        ds.code                     AS decision_semestre,
        st.code                     AS etat_inscription
FROM        INSCRIPTION i
JOIN        ETUDIANT  et ON et.id_etudiant   = i.id_etudiant
LEFT JOIN   DECISION  da ON da.id_decision   = i.id_decision
LEFT JOIN   DECISION  ds ON ds.id_decision   = i.id_decision_sem
LEFT JOIN   ETAT      st ON st.id_etat       = i.id_etat;

PRAGMA foreign_keys = ON;
