import asyncio
from tools.seed import run_seed

if __name__ == "__main__":
    print("Seeding Trilho MongoDB database...")
    asyncio.run(run_seed())
    print("Database seeding completed!")
