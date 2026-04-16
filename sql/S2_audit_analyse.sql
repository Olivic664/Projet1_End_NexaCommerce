-- ============================================================
-- NexaCommerce Cameroun – Semaine 2
-- Audit SQL & Analyse de la Base de Données
-- Auteur : Mahop Olivier Constantin (Olivic)
-- Date   : Mars 2026
-- ============================================================

USE nexacommerce;

-- ============================================================
-- PARTIE 1 : AUDIT DE QUALITÉ
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 1.1 Commandes orphelines (sans client correspondant)
-- ────────────────────────────────────────────────────────────
-- Objectif : Identifier les commandes dont le customer_id
-- n'existe pas dans la table customers.

SELECT
    COUNT(*) AS nb_commands_orphelines,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS pct_orphelines
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

-- Détail des commandes orphelines par ville
SELECT
    TRIM(LOWER(o.city)) AS ville,
    COUNT(*) AS nb_orphelines
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL
GROUP BY TRIM(LOWER(o.city))
ORDER BY nb_orphelines DESC;

-- ────────────────────────────────────────────────────────────
-- 1.2 Montants négatifs ou nuls
-- ────────────────────────────────────────────────────────────
-- Objectif : Repérer les anomalies financières.

SELECT
    COUNT(CASE WHEN total_amount_xaf < 0 THEN 1 END) AS nb_montants_negatifs,
    COUNT(CASE WHEN total_amount_xaf = 0 THEN 1 END) AS nb_montants_nuls,
    COUNT(CASE WHEN total_amount_xaf IS NULL THEN 1 END) AS nb_montants_manquants,
    ROUND(COUNT(CASE WHEN total_amount_xaf < 0 THEN 1 END) * 100.0
          / COUNT(*), 2) AS pct_negatifs,
    COUNT(*) AS total_commandes
FROM orders;

-- ────────────────────────────────────────────────────────────
-- 1.3 Doublons dans la table customers
-- ────────────────────────────────────────────────────────────
-- Objectif : Identifier les clients ayant plusieurs entrées.
-- Note : La détection réelle nécessite la normalisation des
-- téléphones, mais on peut déjà repérer les doublons évidents.

-- Doublons par nom exact (après nettoyage casse)
SELECT
    TRIM(LOWER(name)) AS nom_normalise,
    COUNT(*) AS nb_occurrences,
    GROUP_CONCAT(customer_id ORDER BY customer_id) AS ids_concernes
FROM customers
WHERE name IS NOT NULL
GROUP BY TRIM(LOWER(name))
HAVING COUNT(*) > 1
ORDER BY nb_occurrences DESC
LIMIT 20;

-- Doublons approximatifs par numéro de téléphone
-- (nettoyage basique : suppression des espaces et tirets)
SELECT
    REPLACE(REPLACE(REPLACE(REPLACE(phone, ' ', ''), '-', ''), '(', ''), ')', '') AS phone_clean,
    COUNT(*) AS nb_occurrences,
    GROUP_CONCAT(customer_id ORDER BY customer_id) AS ids_concernes
FROM customers
WHERE phone IS NOT NULL
GROUP BY phone_clean
HAVING COUNT(*) > 1
ORDER BY nb_occurrences DESC
LIMIT 20;

-- ────────────────────────────────────────────────────────────
-- 1.4 Audit des statuts (valeurs non normalisées)
-- ────────────────────────────────────────────────────────────

SELECT
    status,
    COUNT(*) AS nb,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS pct
FROM orders
GROUP BY status
ORDER BY nb DESC;

-- ────────────────────────────────────────────────────────────
-- 1.5 Audit des catégories produits
-- ────────────────────────────────────────────────────────────

SELECT
    product_category,
    COUNT(*) AS nb,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS pct
FROM orders
GROUP BY product_category
ORDER BY nb DESC;


-- ============================================================
-- PARTIE 2 : REQUÊTES ANALYTIQUES AVEC CTEs
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 2.1 Chiffre d'affaires mensuel par ville (12 derniers mois)
-- ────────────────────────────────────────────────────────────
-- Utilisation de CTEs pour structurer la requête.
-- Pré-requis : normaliser city et filtrer les montants valides.

WITH orders_clean AS (
    -- CTE 1 : Normalisation des données
    SELECT
        order_id,
        TRIM(LOWER(city)) AS ville,
        total_amount_xaf,
        -- Extraction année-mois depuis order_date (format hétérogène)
        -- On utilise STR_TO_DATE avec plusieurs formats possibles
        COALESCE(
            STR_TO_DATE(order_date, '%Y-%m-%d %H:%i:%s'),
            STR_TO_DATE(order_date, '%Y-%m-%d %H:%i'),
            STR_TO_DATE(order_date, '%Y/%m/%d %H:%i'),
            STR_TO_DATE(order_date, '%d/%m/%Y %H:%i:%s'),
            STR_TO_DATE(order_date, '%d/%m/%Y %H:%i'),
            STR_TO_DATE(order_date, '%d-%m-%Y %H:%i:%s')
        ) AS order_datetime
    FROM orders
    WHERE total_amount_xaf > 0
),
monthly_revenue AS (
    -- CTE 2 : Agrégation mensuelle par ville
    SELECT
        ville,
        DATE_FORMAT(order_datetime, '%Y-%m') AS mois,
        SUM(total_amount_xaf) AS ca_mensuel,
        COUNT(*) AS nb_commandes,
        ROUND(AVG(total_amount_xaf), 0) AS panier_moyen
    FROM orders_clean
    WHERE order_datetime IS NOT NULL
      AND order_datetime >= DATE_SUB(
          (SELECT MAX(order_datetime) FROM orders_clean),
          INTERVAL 12 MONTH
      )
    GROUP BY ville, DATE_FORMAT(order_datetime, '%Y-%m')
)
SELECT
    ville,
    mois,
    FORMAT(ca_mensuel, 0) AS chiffre_affaires_xaf,
    nb_commandes,
    FORMAT(panier_moyen, 0) AS panier_moyen_xaf
FROM monthly_revenue
ORDER BY ville, mois;

-- ────────────────────────────────────────────────────────────
-- 2.2 Top 10 des meilleurs livreurs
-- ────────────────────────────────────────────────────────────

WITH courier_stats AS (
    SELECT
        o.courier_id,
        c.name AS courier_name,
        COUNT(*) AS total_commandes,
        COUNT(CASE WHEN LOWER(o.status) LIKE '%livr%' THEN 1 END) AS nb_livrees,
        ROUND(AVG(o.delivery_time_min), 1) AS temps_moyen_min,
        ROUND(AVG(o.total_amount_xaf), 0) AS ca_moyen
    FROM orders o
    JOIN couriers c ON o.courier_id = c.courier_id
    WHERE o.total_amount_xaf > 0
    GROUP BY o.courier_id, c.name
)
SELECT
    courier_id,
    courier_name,
    total_commandes,
    nb_livrees,
    ROUND(nb_livrees * 100.0 / total_commandes, 1) AS taux_livraison_pct,
    temps_moyen_min,
    FORMAT(ca_moyen, 0) AS ca_moyen_xaf
FROM courier_stats
ORDER BY nb_livrees DESC
LIMIT 10;


-- ============================================================
-- PARTIE 3 : FONCTIONS DE FENÊTRAGE
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 3.1 Livreurs dont le temps de livraison moyen s'est dégradé
--     sur les 3 derniers mois (RANK, LAG)
-- ────────────────────────────────────────────────────────────

WITH monthly_delivery AS (
    -- Temps moyen de livraison par livreur et par mois
    SELECT
        courier_id,
        DATE_FORMAT(
            COALESCE(
                STR_TO_DATE(order_date, '%Y-%m-%d %H:%i:%s'),
                STR_TO_DATE(order_date, '%Y-%m-%d %H:%i'),
                STR_TO_DATE(order_date, '%d/%m/%Y %H:%i:%s'),
                STR_TO_DATE(order_date, '%d/%m/%Y %H:%i')
            ), '%Y-%m'
        ) AS mois,
        ROUND(AVG(delivery_time_min), 1) AS temps_moyen
    FROM orders
    WHERE delivery_time_min IS NOT NULL
      AND delivery_time_min > 0
    GROUP BY courier_id, mois
    HAVING mois IS NOT NULL
),
with_lag AS (
    -- Ajout du mois précédent via LAG
    SELECT
        courier_id,
        mois,
        temps_moyen,
        LAG(temps_moyen, 1) OVER (
            PARTITION BY courier_id ORDER BY mois
        ) AS temps_mois_precedent,
        LAG(temps_moyen, 2) OVER (
            PARTITION BY courier_id ORDER BY mois
        ) AS temps_2_mois_avant,
        RANK() OVER (
            PARTITION BY courier_id ORDER BY mois DESC
        ) AS rang_mois_recent
    FROM monthly_delivery
),
degradation AS (
    -- Identifier les livreurs avec dégradation continue
    SELECT
        courier_id,
        mois,
        temps_moyen,
        temps_mois_precedent,
        temps_2_mois_avant,
        -- Dégradation = temps croissant sur 3 mois consécutifs
        CASE
            WHEN temps_moyen > temps_mois_precedent
             AND temps_mois_precedent > temps_2_mois_avant
            THEN 'DEGRADATION'
            WHEN temps_moyen > temps_mois_precedent
            THEN 'EN_HAUSSE'
            ELSE 'STABLE_OU_AMELIORE'
        END AS tendance
    FROM with_lag
    WHERE rang_mois_recent = 1  -- Dernier mois disponible
      AND temps_mois_precedent IS NOT NULL
)
SELECT
    d.courier_id,
    c.name AS courier_name,
    d.mois AS dernier_mois,
    d.temps_2_mois_avant,
    d.temps_mois_precedent,
    d.temps_moyen AS temps_actuel,
    d.tendance,
    ROUND(d.temps_moyen - d.temps_2_mois_avant, 1) AS variation_3_mois
FROM degradation d
JOIN couriers c ON d.courier_id = c.courier_id
WHERE d.tendance IN ('DEGRADATION', 'EN_HAUSSE')
ORDER BY d.temps_moyen - COALESCE(d.temps_2_mois_avant, d.temps_mois_precedent) DESC
LIMIT 15;


-- ============================================================
-- PARTIE 4 : VUE v_order_kpis
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 4.1 Vue centralisant les KPIs par ville et par mois
-- ────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW v_order_kpis AS
WITH orders_norm AS (
    SELECT
        order_id,
        customer_id,
        TRIM(LOWER(city)) AS ville,
        total_amount_xaf,
        delivery_time_min,
        courier_id,
        -- Normalisation du statut
        CASE
            WHEN LOWER(TRIM(status)) LIKE '%livr%' THEN 'delivered'
            WHEN LOWER(TRIM(status)) LIKE '%retard%' THEN 'late'
            WHEN LOWER(TRIM(status)) LIKE '%annul%' THEN 'cancelled'
            WHEN LOWER(TRIM(status)) LIKE '%cours%' THEN 'in_progress'
            ELSE 'unknown'
        END AS status_norm,
        -- Parsing de la date
        COALESCE(
            STR_TO_DATE(order_date, '%Y-%m-%d %H:%i:%s'),
            STR_TO_DATE(order_date, '%Y-%m-%d %H:%i'),
            STR_TO_DATE(order_date, '%Y/%m/%d %H:%i'),
            STR_TO_DATE(order_date, '%d/%m/%Y %H:%i:%s'),
            STR_TO_DATE(order_date, '%d/%m/%Y %H:%i'),
            STR_TO_DATE(order_date, '%d-%m-%Y %H:%i:%s')
        ) AS order_datetime
    FROM orders
)
SELECT
    ville,
    DATE_FORMAT(order_datetime, '%Y-%m') AS mois,

    -- Volume
    COUNT(*) AS nb_commandes,
    COUNT(DISTINCT customer_id) AS nb_clients_uniques,

    -- Chiffre d'affaires
    SUM(CASE WHEN total_amount_xaf > 0 THEN total_amount_xaf ELSE 0 END) AS ca_total,
    ROUND(AVG(CASE WHEN total_amount_xaf > 0 THEN total_amount_xaf END), 0) AS panier_moyen,

    -- Taux de livraison à temps
    ROUND(
        SUM(CASE WHEN status_norm = 'delivered' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN status_norm IN ('delivered', 'late') THEN 1 ELSE 0 END), 0),
        1
    ) AS taux_livraison_a_temps_pct,

    -- Taux de retard
    ROUND(
        SUM(CASE WHEN status_norm = 'late' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        1
    ) AS taux_retard_pct,

    -- Taux d'annulation
    ROUND(
        SUM(CASE WHEN status_norm = 'cancelled' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        1
    ) AS taux_annulation_pct,

    -- Temps de livraison moyen (hors outliers > 300 min)
    ROUND(AVG(
        CASE
            WHEN delivery_time_min > 0
             AND delivery_time_min <= 300
             AND status_norm IN ('delivered', 'late')
            THEN delivery_time_min
        END
    ), 1) AS temps_livraison_moyen_min,

    -- Nombre de livreurs actifs
    COUNT(DISTINCT courier_id) AS nb_livreurs

FROM orders_norm
WHERE order_datetime IS NOT NULL
GROUP BY ville, DATE_FORMAT(order_datetime, '%Y-%m');

-- Vérification de la vue
-- SELECT * FROM v_order_kpis ORDER BY ville, mois LIMIT 20;


-- ============================================================
-- PARTIE 5 : OPTIMISATION (EXPLAIN + INDEX)
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 5.1 Analyse du plan d'exécution – Requête CA par ville
-- ────────────────────────────────────────────────────────────

EXPLAIN
SELECT
    TRIM(LOWER(city)) AS ville,
    SUM(total_amount_xaf) AS ca_total
FROM orders
WHERE total_amount_xaf > 0
GROUP BY TRIM(LOWER(city));

-- Résultat attendu : Full Table Scan (type=ALL)
-- Problème : L'index idx_orders_city existe mais TRIM(LOWER())
-- empêche son utilisation (pas de SARGability).
--
-- Solution recommandée : Ajouter une colonne générée normalisée
-- ou un index sur expression (MySQL 8.0+) :
--
-- ALTER TABLE orders
--   ADD COLUMN city_normalized VARCHAR(50)
--   GENERATED ALWAYS AS (TRIM(LOWER(city))) STORED;
--
-- CREATE INDEX idx_orders_city_norm ON orders(city_normalized);

-- ────────────────────────────────────────────────────────────
-- 5.2 Analyse du plan d'exécution – Jointure orders/customers
-- ────────────────────────────────────────────────────────────

EXPLAIN
SELECT
    c.customer_id,
    c.name,
    COUNT(o.order_id) AS nb_commandes,
    SUM(o.total_amount_xaf) AS ca_total
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
WHERE o.total_amount_xaf > 0
GROUP BY c.customer_id, c.name
ORDER BY ca_total DESC
LIMIT 20;

-- Résultat attendu : L'index idx_orders_customer aide la jointure
-- mais le GROUP BY + ORDER BY peut nécessiter un filesort.
--
-- Index recommandé (composite couvrant) :
-- CREATE INDEX idx_orders_customer_amount
--   ON orders(customer_id, total_amount_xaf);
--
-- Cet index permet à MySQL de :
--   1. Faire la jointure via customer_id (première colonne)
--   2. Filtrer total_amount_xaf > 0 (deuxième colonne)
--   3. Éviter un accès table pour l'agrégation (index covering)

-- ────────────────────────────────────────────────────────────
-- 5.3 Proposition d'index supplémentaires
-- ────────────────────────────────────────────────────────────

-- Index composite pour les requêtes de KPIs par ville+date
-- CREATE INDEX idx_orders_city_date ON orders(city, order_date(10));

-- Index pour l'analyse des livreurs par statut
-- CREATE INDEX idx_orders_courier_status ON orders(courier_id, status);

-- Index pour la recherche de commandes par montant
-- CREATE INDEX idx_orders_amount ON orders(total_amount_xaf);


-- ============================================================
-- FIN DU SCRIPT – Semaine 2
-- ============================================================
