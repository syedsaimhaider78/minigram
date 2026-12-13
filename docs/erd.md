# Minigram Entity-Relationship Diagram

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--o{ POST : authors
    USER ||--o{ COMMENT : writes
    USER ||--o{ LIKE : gives
    POST ||--o{ COMMENT : has
    POST ||--o{ LIKE : receives
    USER ||--o{ FOLLOW : follows
    USER ||--o{ FOLLOW : followed_by

    USER {
        int id PK
        string username
        string email
        string password
    }

    PROFILE {
        int id PK
        int user_id FK
        text bio
        string avatar
    }

    POST {
        int id PK
        int author_id FK
        string image
        text caption
        datetime created_at
    }

    FOLLOW {
        int id PK
        int follower_id FK
        int following_id FK
        datetime created_at
    }

    LIKE {
        int id PK
        int user_id FK
        int post_id FK
        datetime created_at
    }

    COMMENT {
        int id PK
        int user_id FK
        int post_id FK
        text text
        datetime created_at
    }
```

## Rules

- `PROFILE.user_id` is a one-to-one unique foreign key referencing `USER.id`.
- In `FOLLOW`, `(follower, following)` must be unique, and a user cannot follow themselves (`follower != following`).
- In `LIKE`, `(user, post)` must be unique so a user can like a post at most once.
- Indexes: `POST(author, created_at)` and `FOLLOW(follower)`.
