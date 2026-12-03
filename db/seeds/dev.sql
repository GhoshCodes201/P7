-- Development seed data. Summaries are original P7 copy, not imported text.

INSERT INTO destinations (slug, name, kind, state, summary, location) VALUES
    (
        'delhi',
        'Delhi',
        'city',
        'Delhi',
        'India''s capital, where Mughal monuments, bazaars, and a fast-moving food scene sit side by side.',
        ST_SetSRID(ST_MakePoint(77.2090, 28.6139), 4326)::geography
    ),
    (
        'jaipur',
        'Jaipur',
        'city',
        'Rajasthan',
        'The Pink City: hill forts, block-printed textiles, and long evenings of Rajasthani food.',
        ST_SetSRID(ST_MakePoint(75.7873, 26.9124), 4326)::geography
    ),
    (
        'varanasi',
        'Varanasi',
        'city',
        'Uttar Pradesh',
        'One of the world''s oldest living cities, arranged along the ghats of the Ganges.',
        ST_SetSRID(ST_MakePoint(82.9739, 25.3176), 4326)::geography
    ),
    (
        'hampi',
        'Hampi',
        'town',
        'Karnataka',
        'A boulder-strewn landscape of Vijayanagara ruins, temples, and slow guesthouse lanes.',
        ST_SetSRID(ST_MakePoint(76.4600, 15.3350), 4326)::geography
    ),
    (
        'kochi',
        'Kochi',
        'city',
        'Kerala',
        'A port city of colonial lanes, Chinese fishing nets, spice markets, and Kerala backwater access.',
        ST_SetSRID(ST_MakePoint(76.2673, 9.9312), 4326)::geography
    ),
    (
        'mcleodganj',
        'McLeod Ganj',
        'town',
        'Himachal Pradesh',
        'A mountain base above Dharamshala with Tibetan food, monasteries, and Dhauladhar trailheads.',
        ST_SetSRID(ST_MakePoint(76.3215, 32.2427), 4326)::geography
    )
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    kind = EXCLUDED.kind,
    state = EXCLUDED.state,
    summary = EXCLUDED.summary,
    location = EXCLUDED.location,
    updated_at = now();

INSERT INTO guides (destination_id, slug, title, body, published_at)
SELECT id, 'delhi-first-timers', 'Delhi for first-timers',
       'Start early at Humayun''s Tomb, cross to the Red Fort and Chandni Chowk, then finish with kebabs in Old Delhi. Keep one day for Mehrauli and the Qutub complex.',
       now()
FROM destinations WHERE slug = 'delhi'
ON CONFLICT (slug) DO UPDATE SET
    title = EXCLUDED.title, body = EXCLUDED.body, updated_at = now();

INSERT INTO guides (destination_id, slug, title, body, published_at)
SELECT id, 'jaipur-three-days', 'Three days in Jaipur',
       'Pair Amber Fort with the old city on day one, give day two to museums and markets, and use day three for a slow walk through the Aravalli foothills.',
       now()
FROM destinations WHERE slug = 'jaipur'
ON CONFLICT (slug) DO UPDATE SET
    title = EXCLUDED.title, body = EXCLUDED.body, updated_at = now();

INSERT INTO guides (destination_id, slug, title, body, published_at)
SELECT id, 'varanasi-ghats', 'Reading the ghats',
       'Walk the river at sunrise and again at dusk. The ghats change character by the hour; leave room for tea, boats, and unhurried observation.',
       now()
FROM destinations WHERE slug = 'varanasi'
ON CONFLICT (slug) DO UPDATE SET
    title = EXCLUDED.title, body = EXCLUDED.body, updated_at = now();
