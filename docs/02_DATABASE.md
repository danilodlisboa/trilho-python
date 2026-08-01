# 02 - Database Schema & Beanie ODM Models

**Trilho** relies strictly on **MongoDB** as its single database engine. Schema definitions and indexes are managed in Python via **Beanie ODM** (which builds on Pydantic and Motor).

## Collections Overview

### 1. `User` Collection (`users`)
- `_id`: `ObjectId` (Mapped to Python `id` string)
- `name`: `str`
- `email`: `Indexed(str, unique=True)`
- `password_hash`: `str`
- `avatar_url`: `Optional[str]`
- `created_at`: `datetime`

### 2. `Board` Collection (`boards`)
- `_id`: `ObjectId`
- `title`: `str`
- `description`: `Optional[str]`
- `owner_id`: `Link[User]`
- `member_ids`: `List[Link[User]]`
- `created_at`: `datetime`

### 3. `Column` Collection (`columns`)
- `_id`: `ObjectId`
- `board_id`: `Link[Board]`
- `title`: `str`
- `order`: `int`
- `created_at`: `datetime`

### 4. `Card` Collection (`cards`)
- `_id`: `ObjectId`
- `board_id`: `Link[Board]`
- `column_id`: `Link[Column]`
- `title`: `str`
- `description`: `Optional[str]`
- `priority`: `Enum("high", "medium", "low")`
- `due_date`: `Optional[datetime]`
- `assignee_id`: `Optional[Link[User]]`
- `checklist`: `List[ChecklistItem]` (Embedded sub-documents `{ id: str, text: str, completed: bool }`)
- `order`: `int`
- `created_at`: `datetime`
