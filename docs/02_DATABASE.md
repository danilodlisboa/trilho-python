# 02 - Database Schema & Data Models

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
- `member_ids`: `List[Link[User]]` (Accepted board members)
- `invitations`: `List[BoardInvitation]` (Embedded list of invitations)
- `created_at`: `datetime`

#### Embedded `BoardInvitation` Model
- `id`: `str` (UUID string)
- `email`: `str` (Invited user's email address)
- `status`: `str` (`"pending"` | `"accepted"` | `"declined"`)
- `invited_by`: `Optional[str]` (User ID string of inviter)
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
- `priority`: `Enum` (`"high"` | `"medium"` | `"low"`)
- `due_date`: `Optional[datetime]`
- `assignee_id`: `Optional[Link[User]]` (Restricted strictly to accepted board members)
- `checklist`: `List[ChecklistItem]` (Embedded list of sub-tasks)
- `order`: `int`
- `created_at`: `datetime`
