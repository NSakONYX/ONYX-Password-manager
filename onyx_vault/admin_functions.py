import random

from onyx_vault import onyx_core


def seed_test_entries(db, crypto, count: int = 100) -> None:
    services = [
        "Netflix",
        "Steam",
        "Allegro",
        "GitHub",
        "Gmail",
        "Discord",
        "Spotify",
        "OLX",
        "XTB",
        "Revolut",
        "PayPal",
        "Amazon",
        "EpicGames",
        "BattleNet",
        "LinkedIn",
        "Reddit",
        "Twitch",
        "Vinted",
        "InPost",
        "mBank",
        "ING",
        "PKO",
        "ProtonMail",
        "Cloudflare",
        "Santander",
        "Pekao",
        "Millennium",
        "AliorBank",
        "CreditAgricole",
        "Ceneo",
        "Empik",
        "Morele",
        "X-kom",
        "MediaExpert",
        "RTVEuroAGD",
        "Zalando",
        "eBay",
        "AliExpress",
        "Temu",
        "Booking",
        "Airbnb",
        "Uber",
        "Bolt",
        "PysznePl",
        "Glovo",
        "YouTube",
        "HBO_Max",
        "DisneyPlus",
        "PrimeVideo",
        "CanalPlus",
        "PlayerPl",
        "CDA",
        "GitLab",
        "Bitbucket",
        "DockerHub",
        "DigitalOcean",
        "AWS",
        "Hetzner",
        "OVHcloud",
        "Vercel",
        "Supabase",
        "OpenAI",
        "TradingView",
        "Binance",
        "Kraken",
        "Bybit",
        "GOG",
        "Ubisoft",
        "EA_App",
        "RockstarGames",
        "PlayStation",
        "Xbox",
        "Nintendo",
        "Dropbox",
        "Mega",
        "Notion",
        "Figma",
        "Slack",
        "Zoom",
        "Facebook",
        "Instagram",
        "TikTok",
        "X_Twitter",
    ]

    domains = [
        "gmail.com",
        "wp.pl",
        "o2.pl",
        "proton.me",
        "outlook.com",
        "onet.pl",
        "interia.pl",
        "tlen.pl",
        "icloud.com",
        "yahoo.com",
        "pm.me",
        "tutanota.com",
        "gazeta.pl",
        "gmx.com",
        "zoho.eu",
    ]

    users = [
        "nixon",
        "jan.kowalski",
        "dev_konto",
        "kontakt",
        "admin",
        "user99",
        "piotr.nowak",
        "anna.wisniewska",
        "kamil.wojcik",
        "michal.kowalczyk",
        "jakub.kaminski",
        "mateusz.lewandowski",
        "dawid.zielinski",
        "szymon.szymanski",
        "kacper.wozniak",
        "filip.dabrowski",
        "bartek.kozlowski",
        "tomasz.jankowski",
        "lukasz.mazur",
        "marcin.kwiatkowski",
        "pawel.krawczyk",
        "adam.piotrowski",
        "krzysztof.grabowski",
        "maciej.nowakowski",
        "patryk.pawlowski",
        "dominik.michalski",
        "sebastian.adamczyk",
        "rafal.dudek",
        "wiktor.zajac",
        "igor.wieczorek",
        "oskar.jablonski",
        "hubert.krol",
        "konrad.majewski",
        "damian.olszewski",
        "arek.stepien",
        "robert.malinowski",
        "grzegorz.jaworski",
        "daniel.wronski",
        "karol.walczak",
        "adrian.rutkowski",
        "m.kowalski",
        "p.nowak",
        "k.wisniewski",
        "biuro",
        "faktury",
        "sklep",
        "rezerwacje",
        "support",
        "info",
        "prywatny",
        "roboczy",
        "backup_acc",
        "gaming_pl",
        "crypto_vault",
        "trader_fx",
        "coding_lab",
    ]

    reused_password = onyx_core.generate_password(16, True, True, True, True, False)

    for i in range(1, count + 1):
        base_service = random.choice(services)
        service = f"{base_service}_{i}" if i > len(services) else base_service
        login = f"{random.choice(users)}@{random.choice(domains)}"

        roll = random.random()
        if roll < 0.10:
            plain_pwd = reused_password
        elif roll < 0.20:
            plain_pwd = f"{base_service}_2026!"
        elif roll < 0.30:
            plain_pwd = onyx_core.generate_password(8, True, False, False, False, False)
        else:
            length = random.randint(14, 20)
            plain_pwd = onyx_core.generate_password(
                length, True, True, True, True, False
            )

        encrypted_pwd = crypto.encrypt_data(plain_pwd)
        db.add_entry(service, login, encrypted_pwd)

    print(f"Dodano {count} testowych wpisów do bazy.")
