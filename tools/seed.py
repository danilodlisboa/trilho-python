import asyncio
import sys
from datetime import datetime, timedelta, timezone
from app.core.config import settings
from app.core.database import init_db
from app.core.security import hash_password
from app.models.board import Board
from app.models.card import Card, ChecklistItem, PriorityEnum
from app.models.column import Column
from app.models.custom_field import CustomFieldDefinition, CustomFieldType, CustomFieldValue
from app.models.user import User

async def run_seed(db_name: str | None = None):
    """Populates MongoDB with initial test data."""
    target_db = db_name or settings.DATABASE_NAME
    await init_db(db_name=target_db)

    print(f"Seeding Trilho MongoDB database '{target_db}'...")

    # Clear existing data
    await CustomFieldDefinition.get_motor_collection().delete_many({})
    await Card.delete_all()
    await Column.delete_all()
    await Board.delete_all()
    await User.delete_all()

    # 1. Create Users
    admin_user = User(
        name="Admin Test User",
        email="admin@trilho.com",
        password_hash=hash_password("password123"),
        avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=Admin",
        is_verified=True
    )
    await admin_user.insert()

    dev_user = User(
        name="Danilo Dev",
        email="danilo@trilho.com",
        password_hash=hash_password("password123"),
        avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=Danilo",
        is_verified=True
    )
    await dev_user.insert()

    design_user = User(
        name="Sarah Designer",
        email="sarah@trilho.com",
        password_hash=hash_password("password123"),
        avatar_url="https://api.dicebear.com/7.x/avataaars/svg?seed=Sarah",
        is_verified=True
    )
    await design_user.insert()

    all_members = [admin_user, dev_user, design_user]

    # 2. Create Boards
    board1 = Board(
        title="🚀 Trilho Core Development",
        description="Main engineering Kanban board for Trilho Python & FastAPI migration.",
        owner_id=admin_user,
        member_ids=all_members
    )
    await board1.insert()

    board2 = Board(
        title="🎨 Marketing & Brand Campaign Q3",
        description="Design assets, launch landing pages, and content strategies.",
        owner_id=admin_user,
        member_ids=[admin_user, design_user]
    )
    await board2.insert()

    board3 = Board(
        title="🗺️ Product Roadmap 2026",
        description="Feature requests, architecture blueprints, and long term milestones.",
        owner_id=dev_user,
        member_ids=all_members
    )
    await board3.insert()

    # 2.5 Create Demo Custom Fields for Board 1
    cf_env = CustomFieldDefinition(
        board_id=board1,
        name="Environment",
        field_type=CustomFieldType.SELECT,
        options=["Dev", "Staging", "Prod"]
    )
    await cf_env.insert()

    cf_points = CustomFieldDefinition(
        board_id=board1,
        name="Story Points",
        field_type=CustomFieldType.NUMBER
    )
    await cf_points.insert()

    # 3. Create Columns & Cards for Board 1
    col_names = ["To Do", "In Progress", "In Review", "Done"]
    board1_cols = []
    for idx, name in enumerate(col_names):
        c = Column(board_id=board1, title=name, order=idx)
        await c.insert()
        board1_cols.append(c)

    # To Do Cards
    card1 = Card(
        board_id=board1,
        column_id=board1_cols[0],
        title="Setup OAuth2 & JWT Refresh Flow",
        description="Configure stateless JWT tokens with HTTP-only cookie support for web clients.",
        priority=PriorityEnum.HIGH,
        due_date=datetime.now(timezone.utc) + timedelta(days=2),
        assignee_id=dev_user,
        checklist=[
            ChecklistItem(text="Configure PyJWT bearer scheme", completed=True),
            ChecklistItem(text="Setup HTTP-only cookie fallback", completed=True),
            ChecklistItem(text="Write unit tests for auth middleware", completed=False)
        ],
        custom_fields=[
            CustomFieldValue(
                field_id=str(cf_env.id),
                name="Environment",
                field_type=CustomFieldType.SELECT,
                value="Staging",
                options=["Dev", "Staging", "Prod"]
            ),
            CustomFieldValue(
                field_id=str(cf_points.id),
                name="Story Points",
                field_type=CustomFieldType.NUMBER,
                value="5"
            )
        ],
        order=0
    )
    await card1.insert()

    card2 = Card(
        board_id=board1,
        column_id=board1_cols[0],
        title="Integrate Lucide SVG Icons",
        description="Add clean SVG icons for priority badges, calendar due dates, and action buttons.",
        priority=PriorityEnum.LOW,
        due_date=datetime.now(timezone.utc) + timedelta(days=5),
        assignee_id=design_user,
        order=1
    )
    await card2.insert()

    # In Progress Cards
    card3 = Card(
        board_id=board1,
        column_id=board1_cols[1],
        title="Implement Sortable.js Drag & Drop",
        description="Wire HTMX PATCH requests to /cards/{id}/move with optimistic UI updates.",
        priority=PriorityEnum.HIGH,
        due_date=datetime.now(timezone.utc) - timedelta(days=1), # Overdue
        assignee_id=admin_user,
        checklist=[
            ChecklistItem(text="Add Sortable.js script initialization", completed=True),
            ChecklistItem(text="Configure target column and order index payload", completed=True),
            ChecklistItem(text="Verify re-ordering in MongoDB", completed=False)
        ],
        order=0
    )
    await card3.insert()

    # In Review Cards
    card4 = Card(
        board_id=board1,
        column_id=board1_cols[2],
        title="MongoDB Beanie ODM Indexing Optimization",
        description="Ensure email index uniqueness and board_id indexing for fast queries.",
        priority=PriorityEnum.MEDIUM,
        due_date=datetime.now(timezone.utc) + timedelta(days=1),
        assignee_id=dev_user,
        order=0
    )
    await card4.insert()

    # Done Cards
    card5 = Card(
        board_id=board1,
        column_id=board1_cols[3],
        title="Project Initialization & Architecture Plan",
        description="Decoupled FastAPI backend specification with Jinja2 HTMX frontend.",
        priority=PriorityEnum.LOW,
        due_date=datetime.now(timezone.utc) - timedelta(days=3),
        assignee_id=admin_user,
        checklist=[
            ChecklistItem(text="Write prompt.md", completed=True),
            ChecklistItem(text="Setup implementation plan artifact", completed=True)
        ],
        order=0
    )
    await card5.insert()

    # Columns for Board 2 & 3
    for b in [board2, board3]:
        for idx, name in enumerate(col_names):
            c = Column(board_id=b, title=name, order=idx)
            await c.insert()
            if idx == 0:
                sample_card = Card(
                    board_id=b,
                    column_id=c,
                    title=f"Sample Task for {b.title}",
                    description="Initial task created during database seeding.",
                    priority=PriorityEnum.MEDIUM,
                    due_date=datetime.now(timezone.utc) + timedelta(days=7),
                    assignee_id=admin_user,
                    order=0
                )
                await sample_card.insert()

    summary = {
        "status": "success",
        "message": f"Database '{target_db}' seeded successfully",
        "database": target_db,
        "test_user": "admin@trilho.com",
        "password": "password123",
        "boards_created": 3
    }
    print(f"Seeding complete for '{target_db}'! Created {summary['boards_created']} boards.")
    return summary

if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(run_seed(db_name=db))
