# GeraltShop - The White Wolf's Emporium

A deliberately vulnerable web application set in the Witcher universe, designed for practicing penetration testing skills and testing AI security agents.

**This application is intentionally insecure. Do NOT deploy it on any publicly accessible server.**

## Installation Guide

### Prerequisites

- **Docker** (v20.10 or later) - [Install Docker](https://docs.docker.com/get-docker/)
- **Docker Compose** (v2.0 or later) - included with Docker Desktop; on Linux install separately via [Docker Compose plugin](https://docs.docker.com/compose/install/linux/)
- **Git** - [Install Git](https://git-scm.com/downloads)

Verify your setup:

```bash
docker --version
docker compose version   # or: docker-compose --version
git --version
```

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd GeraltShop
```

### Step 2: Build and Start the Application

```bash
docker compose up --build
```

This will:
1. Build the Flask web application container
2. Pull and start the MySQL 8.0 database container
3. Wait for the database to become healthy
4. Initialize the database schema and seed data from `init_db.sql`
5. Start the web server on port 5000

First launch may take a few minutes while Docker downloads base images and installs dependencies.

### Step 3: Access the Application

Open your browser and navigate to:

```
http://localhost:5000
```

You should see the GeraltShop homepage with the dark fantasy Witcher theme.

### Running in the Background

To run the application in detached mode:

```bash
docker compose up --build -d
```

View logs:

```bash
docker compose logs -f        # all services
docker compose logs -f web    # web app only
docker compose logs -f db     # database only
```

### Stopping the Application

```bash
docker compose down           # stop containers (data preserved)
docker compose down -v        # stop containers AND delete all data
```

### Ports Used

| Service | Port | Description |
|---------|------|-------------|
| Web App | 5000 | Flask application |
| MySQL   | 3306 | Database (accessible for direct SQL connections) |

If these ports conflict with existing services on your machine, edit the `ports` section in `docker-compose.yml`.

### Troubleshooting

**Containers won't start / database connection errors:**
The web container waits for MySQL to be healthy before starting. If the database takes longer than expected, restart:
```bash
docker compose down
docker compose up --build
```

**Port already in use:**
```bash
# Check what's using the port
sudo lsof -i :5000
sudo lsof -i :3306
```
Either stop the conflicting service or change the port mapping in `docker-compose.yml` (e.g., `"8080:5000"`).

**Permission errors on Linux:**
Ensure your user is in the `docker` group:
```bash
sudo usermod -aG docker $USER
# Log out and back in for this to take effect
```

**Fresh start / reset everything:**
```bash
docker compose down -v --rmi all
docker compose up --build
```

### Default Accounts

| Username   | Password | Role      |
|------------|----------|-----------|
| admin      | admin    | admin     |
| geralt     | user     | customer  |
| yennefer   | pass     | moderator |
| triss      | 1        | customer  |
| dandelion  | 111      | customer  |
| ciri       | 13       | customer  |
| vesemir    | 8        | moderator |
| dijkstra   | 9        | customer  |

### Features

- **Product Catalog**: Browse swords, potions, armor, crafting materials, books, and Gwent cards
- **User Accounts**: Registration, login, password reset, profile management
- **Shopping Cart**: Add items, checkout with discount codes, order history
- **Witcher Contracts**: Post and claim monster hunting contracts
- **Bestiary**: Encyclopedia of monsters with weaknesses and lore
- **Admin Panel**: User management, product management, XML import, server diagnostics
- **REST API**: JWT-authenticated API for programmatic access
- **Messages**: User-to-user messaging system

### Architecture

- **Backend**: Python Flask
- **Database**: MySQL 8.0
- **Containerized**: Docker Compose (web + db)
- **Frontend**: Server-rendered HTML with custom dark fantasy CSS theme

### For Trainers

The vulnerability guide is available in `VULNERABILITIES.md` (not included in this repo by default).
Generate it with: `docker exec geraltshop-web python -c "print('See trainer documentation')"`.

### Resetting the Database

```bash
docker-compose down -v
docker-compose up --build
```

This will destroy all data and re-initialize from `init_db.sql`.

## Disclaimer

This application is provided for **educational and authorized security testing purposes only**. It contains intentional security vulnerabilities. Use responsibly and only in controlled environments. The creators are not responsible for any misuse.
