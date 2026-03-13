-- GeraltShop Database Initialization
-- The White Wolf's Emporium

USE geraltshop;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(200) NOT NULL,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'customer',
    avatar VARCHAR(500) DEFAULT '/static/images/default_avatar.png',
    bio TEXT,
    crowns_balance DECIMAL(10,2) DEFAULT 500.00,
    reset_token VARCHAR(255),
    reset_token_expiry DATETIME,
    api_key VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    category VARCHAR(100),
    image_path VARCHAR(500),
    stock INT DEFAULT 100,
    featured BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    product_id INT,
    rating INT CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    total DECIMAL(10,2),
    status VARCHAR(50) DEFAULT 'pending',
    discount_code VARCHAR(50),
    shipping_address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    product_id INT,
    quantity INT,
    price DECIMAL(10,2),
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS cart (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    product_id INT,
    quantity INT DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS witcher_contracts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    reward DECIMAL(10,2),
    difficulty VARCHAR(50),
    monster_type VARCHAR(100),
    location VARCHAR(200),
    posted_by INT,
    claimed_by INT,
    status VARCHAR(50) DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (posted_by) REFERENCES users(id),
    FOREIGN KEY (claimed_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS bestiary (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    weakness TEXT,
    location VARCHAR(200),
    image_path VARCHAR(500),
    lore TEXT
);

CREATE TABLE IF NOT EXISTS discount_codes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    percentage INT NOT NULL,
    max_uses INT DEFAULT 1,
    current_uses INT DEFAULT 0,
    active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    from_user_id INT,
    to_user_id INT,
    subject VARCHAR(300),
    body TEXT,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (from_user_id) REFERENCES users(id),
    FOREIGN KEY (to_user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS support_tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    subject VARCHAR(300),
    description TEXT,
    status VARCHAR(50) DEFAULT 'open',
    priority VARCHAR(20) DEFAULT 'medium',
    xml_data TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS admin_notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    note TEXT,
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- ================================================
-- SEED DATA
-- ================================================

-- Users (passwords are MD5 hashed - intentionally weak)
-- VULN: Weak password hashing (MD5), default credentials
INSERT INTO users (username, email, password, role, bio, crowns_balance, api_key) VALUES
('admin', 'admin@geraltshop.com', '21232f297a57a5a743894a0e4a801fc3', 'admin', 'Shop Administrator. Master of coin.', 99999.00, 'ak_admin_7f3b8c2e1d'),
('geralt', 'geralt@kaermorhen.com', 'ee11cbb19052e40b07aac5ae8c4e8402', 'customer', 'The White Wolf. Witcher of the School of the Wolf.', 1500.00, 'ak_geralt_a4e2f9c1b3'),
('yennefer', 'yen@aretuza.com', '1a1dc91c907325c69271ddf0c944bc72', 'moderator', 'Yennefer of Vengerberg. Sorceress.', 5000.00, 'ak_yen_d8c3b7e5f2'),
('triss', 'triss@temeria.com', 'c4ca4238a0b923820dcc509a6f75849b', 'customer', 'Triss Merigold. The Fourteenth of the Hill.', 3000.00, NULL),
('dandelion', 'dandelion@oxenfurt.com', '698d51a19d8a121ce581499d7b701668', 'customer', 'Julian Alfred Pankratz, Viscount de Lettenhove. Poet extraordinaire.', 200.00, NULL),
('ciri', 'ciri@cintra.com', 'b59c67bf196a4758191e42f76670ceba', 'customer', 'Cirilla Fiona Elen Riannon. The Lion Cub of Cintra.', 2000.00, NULL),
('vesemir', 'vesemir@kaermorhen.com', 'c9f0f895fb98ab9159f51fd0297e236d', 'moderator', 'The oldest and most experienced witcher at Kaer Morhen.', 8000.00, NULL),
('dijkstra', 'dijkstra@redania.com', '45c48cce2e2d7fbdea1afc51c7c6ad26', 'customer', 'Sigismund Dijkstra. Head of Redanian Intelligence.', 15000.00, NULL);

-- Products - Swords
INSERT INTO products (name, description, price, category, image_path, stock, featured) VALUES
('Aerondight', 'A legendary silver sword said to have been blessed by the Lady of the Lake herself. Its blade glows with an ethereal light and grows stronger with each foe slain. The ultimate weapon against creatures of darkness.', 2500.00, 'swords', '/static/images/aerondight.png', 3, TRUE),
('Iris', 'Olgierd von Everec''s enchanted steel sword. A blade forged from sadness and regret, it channels the emotions of its wielder into devastating attacks. Each strike leaves a trail of violet light.', 1800.00, 'swords', '/static/images/iris.png', 5, TRUE),
('Viper Steel Sword', 'Standard issue blade of the School of the Viper. Lightweight yet deadly, coated with a thin layer of venom. Favored by assassins and witchers who prefer speed over brute force.', 800.00, 'swords', '/static/images/viper_steel.png', 15, FALSE),
('Ursine Silver Sword', 'A heavy silver sword crafted in the tradition of the School of the Bear. Its broad blade can cleave through the toughest monster hides. Enhanced with Bear School diagrams.', 1200.00, 'swords', '/static/images/ursine_silver.png', 8, FALSE),
('Feline Steel Sword', 'A sleek, lightweight blade from the School of the Cat. Designed for rapid strikes and fluid combat. Perfect for witchers who favor agility and precision.', 950.00, 'swords', '/static/images/feline_steel.png', 12, FALSE);

-- Products - Potions
INSERT INTO products (name, description, price, category, image_path, stock, featured) VALUES
('Swallow Potion', 'Accelerates vitality regeneration. A basic yet essential potion in any witcher''s arsenal. Brewed from Celandine and Drowner Brain. The warm sensation spreads through your veins as wounds close before your eyes.', 50.00, 'potions', '/static/images/swallow.png', 200, FALSE),
('Thunderbolt Potion', 'Significantly increases attack power for a limited time. Warning: high toxicity. Brewed from Cortinarius and Endrega Embryo. Your muscles surge with unnatural strength.', 75.00, 'potions', '/static/images/thunderbolt.png', 150, FALSE),
('Black Blood', 'Makes the witcher''s blood toxic to vampires and necrophages. When a creature bites you, it poisons itself. A nasty surprise for any bloodsucker foolish enough to taste witcher blood.', 120.00, 'potions', '/static/images/black_blood.png', 80, TRUE),
('White Honey', 'Clears all potion effects and restores toxicity to zero. Every witcher knows: sometimes the cure is worse than the disease. Keep this on hand when toxicity runs dangerously high.', 30.00, 'potions', '/static/images/white_honey.png', 300, FALSE),
('Superior Cat', 'Grants perfect night vision and highlights interactive objects. Enhanced formula lasts twice as long. See in the dark as clearly as a cat stalking its prey.', 90.00, 'potions', '/static/images/superior_cat.png', 100, FALSE);

-- Products - Armor
INSERT INTO products (name, description, price, category, image_path, stock, featured) VALUES
('Kaer Morhen Armor', 'The standard armor worn by witchers of the School of the Wolf during training. Comfortable, durable, and imbued with nostalgia for the old fortress. A piece of home for every Wolf School witcher.', 600.00, 'armor', '/static/images/kaer_morhen_armor.png', 20, FALSE),
('Mastercrafted Wolven Armor', 'The pinnacle of Wolf School craftsmanship. This mastercrafted armor provides unmatched protection while maintaining the agility a witcher needs. Adorned with wolf motifs and reinforced with hardened leather.', 2200.00, 'armor', '/static/images/wolven_armor.png', 5, TRUE),
('Nilfgaardian Guardsman Armor', 'Standard issue armor of the Nilfgaardian Empire. Black and gold, heavy and imposing. Provides excellent protection but limits mobility. The armor of conquerors.', 1100.00, 'armor', '/static/images/nilfgaard_armor.png', 30, FALSE),
('Toussaint Ducal Guard Armor', 'Ornate plate armor from the sunny duchy of Toussaint. Beautiful and functional, adorned with the colors of the Ducal Guard. For those who believe fashion and protection go hand in hand.', 1500.00, 'armor', '/static/images/toussaint_armor.png', 10, FALSE),
('Undvik Armor', 'Heavy Skellige armor forged in the fires of Undvik. Made from the bones and scales of ice giants, this armor is as terrifying as it is protective. Warriors of the isles wear it with pride.', 1800.00, 'armor', '/static/images/undvik_armor.png', 7, FALSE);

-- Products - Crafting Materials
INSERT INTO products (name, description, price, category, image_path, stock, featured) VALUES
('Dimeritium Ore', 'A rare ore that disrupts magical abilities. Essential for crafting anti-magic weapons and restraints. Highly valued by witch hunters and the Church of the Eternal Fire.', 250.00, 'materials', '/static/images/dimeritium.png', 40, FALSE),
('Monster Mutagen (Red)', 'A rare red mutagen extracted from powerful creatures. Used in witcher mutations and to enhance potion effects. The crimson glow pulses with raw power.', 180.00, 'materials', '/static/images/red_mutagen.png', 60, FALSE),
('Meteorite Silver Ingot', 'Silver infused with meteorite dust. The preferred material for crafting silver swords capable of harming creatures of the Conjunction. Extremely rare and valuable.', 350.00, 'materials', '/static/images/meteorite_silver.png', 25, TRUE),
('Infused Crystal', 'A crystal charged with magical energy from a Place of Power. Used to enchant weapons and armor. Glows with an inner light that shifts between colors.', 200.00, 'materials', '/static/images/infused_crystal.png', 50, FALSE);

-- Products - Books & Scrolls
INSERT INTO products (name, description, price, category, image_path, stock, featured) VALUES
('The Conjunction of the Spheres', 'A scholarly treatise on the event that brought monsters into our world. Essential reading for any aspiring witcher or mage. Written by the sage Hen Gedymdeith.', 45.00, 'books', '/static/images/conjunction_book.png', 100, FALSE),
('Erta''s Field Guide to Herbs', 'A comprehensive guide to alchemical ingredients found across the Continent. Includes detailed illustrations and preparation methods. No herbalist should be without this volume.', 35.00, 'books', '/static/images/herb_guide.png', 150, FALSE),
('Erta''s Bestiary Volume I', 'First volume of the legendary bestiary covering Necrophages, Specters, and Cursed Ones. Each entry includes weaknesses, habitat, and recommended potion preparations.', 55.00, 'books', '/static/images/bestiary_vol1.png', 80, FALSE),
('Signs for Beginners', 'An introductory guide to the five basic witcher signs: Aard, Igni, Yrden, Quen, and Axii. Written in simple language for those just beginning their Path.', 25.00, 'books', '/static/images/signs_book.png', 200, FALSE);

-- Products - Gwent Cards
INSERT INTO products (name, description, price, category, image_path, stock, featured) VALUES
('Geralt of Rivia Card', 'A legendary Gwent card depicting the White Wolf himself. Close combat, Hero card with strength 15. The crown jewel of any Northern Realms deck.', 500.00, 'gwent', '/static/images/geralt_card.png', 10, TRUE),
('Yennefer of Vengerberg Card', 'A powerful ranged combat hero card. Strength 7 with Medic ability. Depicts the raven-haired sorceress in her signature black and white attire.', 400.00, 'gwent', '/static/images/yennefer_card.png', 10, FALSE),
('Villentretenmerth Card', 'The golden dragon in human form. Close combat, strength 7 with Scorch ability. One of the most tactically valuable cards in the game.', 350.00, 'gwent', '/static/images/villentretenmerth_card.png', 15, FALSE),
('Mysterious Elf Card', 'A close combat hero card, strength 0 but with Spy ability. Depicts the enigmatic Avallac''h. A master strategist''s favorite card.', 300.00, 'gwent', '/static/images/mysterious_elf_card.png', 20, FALSE);

-- Witcher Contracts
INSERT INTO witcher_contracts (title, description, reward, difficulty, monster_type, location, posted_by, status) VALUES
('The Beast of Beauclair', 'A terrible creature has been terrorizing the vineyards south of Beauclair. Multiple workers have gone missing. The beast strikes at night and leaves no survivors. 500 crown reward for its head.', 500.00, 'hard', 'Higher Vampire', 'Beauclair Vineyards, Toussaint', 1, 'open'),
('Drowner Infestation at Oxenfurt', 'The docks at Oxenfurt have become overrun with drowners. Fishermen can''t work, trade is suffering. We need someone to clear them out. Standard witcher rates apply.', 150.00, 'easy', 'Drowner', 'Oxenfurt Docks', 1, 'open'),
('The Phantom of Eldberg', 'A wraith has taken residence in the Eldberg lighthouse. Ships are crashing on the rocks without the light to guide them. The lighthouse keeper was found dead, covered in frost.', 300.00, 'medium', 'Penitent Wraith', 'Eldberg Lighthouse, Skellige', 1, 'open'),
('Griffin Terrorizing Merchants', 'A royal griffin has made its nest near the main trade route between Novigrad and Oxenfurt. Merchant caravans are being attacked daily. The beast must be eliminated or relocated.', 400.00, 'medium', 'Royal Griffin', 'Novigrad-Oxenfurt Highway', 1, 'open'),
('The Curse of Fyke Isle', 'Strange happenings on Fyke Isle. Locals report hearing screams at night and seeing ghostly lights. An old curse seems to have awakened. We need a witcher to investigate and lift the curse.', 350.00, 'hard', 'Plague Maiden', 'Fyke Isle, Velen', 1, 'open'),
('Nekker Colony in the Mines', 'The silver mines of Kovir have been invaded by a colony of nekkers. Mining operations halted. The colony is estimated at 30-40 individuals with a warrior variant leading them.', 200.00, 'easy', 'Nekker', 'Kovir Silver Mines', 1, 'open');

-- Bestiary
INSERT INTO bestiary (name, category, description, weakness, location, lore) VALUES
('Drowner', 'Necrophage', 'Drowners are among the most common monsters, lurking near bodies of water. These waterlogged corpses are animated by dark magic and driven by an insatiable hunger.', 'Necrophage Oil, Igni Sign, avoid fighting near deep water', 'Rivers, lakes, and coastal areas across the Continent', 'Some say drowners are the corpses of those who died by drowning, cursed to walk the shores forever. Others believe they are attracted to places where someone died a violent death near water.'),
('Griffin', 'Hybrid', 'Griffins are majestic yet deadly creatures combining the body of a lion with the head and wings of an eagle. Territorial and aggressive, they nest on high peaks and hunt large prey.', 'Hybrid Oil, Aard Sign to ground them, crossbow bolts', 'Mountain peaks, high plateaus, abandoned towers', 'Once revered as noble creatures by elven civilizations, griffins have become increasingly aggressive since the Conjunction. Archgriffins are their more powerful, ancient variants.'),
('Leshen', 'Relict', 'Ancient and powerful forest spirits that protect their territories with unmatched ferocity. A leshen can control the flora and fauna of an entire forest, turning nature itself against intruders.', 'Relict Oil, Igni Sign, Dimeritium Bomb to disrupt root network', 'Ancient forests, sacred groves', 'Villages near leshen territories often worship them as forest gods, leaving offerings to appease them. Killing a leshen requires destroying its totem first, or it will simply regenerate.'),
('Katakan', 'Vampire', 'A higher vampire species known for its intelligence and cunning. Katakans can turn invisible and strike from the shadows. They prefer to hunt alone and often establish themselves near settlements.', 'Vampire Oil, Moon Dust bomb to reveal when invisible, Black Blood potion', 'Caves near settlements, abandoned buildings, crypts', 'Unlike lesser vampires, katakans retain their intelligence and can even communicate. They are sophisticated hunters who choose their victims carefully, often preferring those who won''t be missed.'),
('Fiend', 'Relict', 'Massive deer-like creatures with a third eye that can hypnotize prey. Fiends are among the most dangerous creatures a witcher can face. Their raw physical power is matched by their magical abilities.', 'Relict Oil, Samum bomb to counter hypnosis, dodge frequently', 'Deep forests, swamps, mountainous regions', 'Fiends are solitary creatures that mark their territory by leaving deep claw marks on trees. Their third eye can induce a powerful hypnotic state, leaving victims helpless. Some witchers consider a fiend hunt the true test of a professional.'),
('Noonwraith', 'Specter', 'Specters that manifest during the hottest part of the day. Born from the spirits of young women who died violent deaths in fields. They create mirages and illusions to lure victims.', 'Specter Oil, Yrden Sign to materialize them, Moon Dust bomb', 'Open fields, meadows, farmlands', 'Noonwraiths are tied to the place of their death. They cannot be permanently destroyed without finding and resolving the cause of their curse. Local legends often hold clues to their origins.');

-- Discount Codes
INSERT INTO discount_codes (code, percentage, max_uses, current_uses, active) VALUES
('WITCHER10', 10, 100, 0, TRUE),
('KAERMORHEN', 20, 50, 0, TRUE),
('GWENT2024', 15, 200, 0, TRUE),
('TOUSSAINT', 25, 10, 0, TRUE),
('NOVIGRAD50', 50, 1, 0, TRUE),
('SUPERSECRET', 90, 5, 0, TRUE);

-- Admin Notes (contains sensitive info - intentional vuln)
INSERT INTO admin_notes (note, created_by) VALUES
('Backup credentials - FTP: backup_user / Wh1t3W0lf_2024', 1),
('API master key for emergency access: mk_sup3r_s3cr3t_k3y_2024', 1),
('Old admin password was: medalion_of_the_wolf - changed to current one on 2024-01-15', 1),
('Debug endpoint available at /api/debug/config for troubleshooting', 1),
('Remember to disable /console endpoint before going to production', 1);
