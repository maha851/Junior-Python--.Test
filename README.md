# Custom Auth API

Backend-приложение на FastAPI, SQLAlchemy, Alembic и PostgreSQL для тестового задания: собственная аутентификация, logout с отзывом токена, мягкое удаление пользователя и управляемая через БД система авторизации.

## Запуск

1. Создайте БД PostgreSQL, например `auth_app`.
2. Установите зависимости:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

3. Настройте переменные окружения:

```bash
cp .env.example .env
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/auth_app"
export SECRET_KEY="local-secret"
```

4. Примените миграции и запустите API:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Документация FastAPI будет доступна на `http://127.0.0.1:8000/docs`.

## Демо-доступы

При старте приложение заполняет минимальные тестовые данные, если роль `admin` еще не создана:

- `admin@example.com` / `admin12345` - администратор
- `user@example.com` / `user12345` - обычный пользователь

## Аутентификация

После `POST /auth/login` клиент получает JWT:

```json
{
  "access_token": "...",
  "token_type": "bearer"
}
```

Дальше токен передается в заголовке:

```http
Authorization: Bearer <access_token>
```

JWT содержит `sub` с id пользователя и `jti` с идентификатором конкретной сессии. Таблица `auth_tokens` хранит выданные `jti`, срок действия и `revoked_at`. Поэтому `POST /auth/logout` реально отзывает текущий токен, а не просто просит клиента удалить его.

Мягкое удаление пользователя реализовано через `DELETE /auth/me`: у записи выставляется `is_active = false`, активные токены отзываются, повторный login невозможен.

## Схема авторизации

Система доступа отделена от бизнес-объектов и хранится в таблицах:

- `users` - учетные записи пользователей.
- `roles` - роли (`admin`, `manager`, `user`).
- `user_roles` - связь многие-ко-многим между пользователями и ролями.
- `business_elements` - защищаемые блоки приложения, например `products`, `orders`, `access_rules`.
- `access_role_rules` - матрица прав роли к элементу.

Поля прав в `access_role_rules`:

- `read_permission` - чтение своих объектов.
- `read_all_permission` - чтение всех объектов.
- `create_permission` - создание объектов.
- `update_permission` - изменение своих объектов.
- `update_all_permission` - изменение всех объектов.
- `delete_permission` - удаление своих объектов.
- `delete_all_permission` - удаление всех объектов.

В mock-views у объектов есть `owner_id`. Если пользователь запрашивает конкретный объект, система сначала проверяет право `*_all_permission`; если его нет, проверяет обычное право и совпадение `owner_id == current_user.id`. Запросы списков требуют `read_all_permission`.

Если пользователь не определен по токену, API возвращает `401`. Если пользователь определен, но права нет, API возвращает `403`.

## Основные endpoints

- `POST /auth/register` - регистрация.
- `POST /auth/login` - вход.
- `POST /auth/logout` - выход и отзыв текущего токена.
- `GET /auth/me` - текущий профиль.
- `PATCH /auth/me` - обновление профиля.
- `DELETE /auth/me` - мягкое удаление аккаунта.

Администраторские endpoints:

- `/admin/roles` - CRUD ролей.
- `/admin/elements` - CRUD защищаемых элементов.
- `/admin/rules` - CRUD правил доступа.
- `POST /admin/users/{user_id}/roles` - назначение роли.
- `DELETE /admin/users/{user_id}/roles/{role_id}` - снятие роли.

Mock business endpoints:

- `/business/products`
- `/business/products/{product_id}`
- `/business/orders`
- `/business/orders/{order_id}`

Для них реализованы методы `GET`, `POST`, `PATCH`, `DELETE` с проверкой правил доступа.
