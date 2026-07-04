# FastAPI Auth API

Небольшой backend для тестового задания. В проекте есть регистрация, login по JWT, logout, мягкое удаление пользователя и собственная RBAC-система: `User -> Role -> AccessRoleRule -> BusinessElement`.

## Что использовал

- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- PyJWT
- passlib + bcrypt

## Как запустить

Создать виртуальное окружение и поставить зависимости:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Создать файл `.env` в корне проекта:

```env
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASS=postgres
DB_NAME=auth_app

SECRET_KEY=local-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Применить миграции и запустить проект:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Swagger будет здесь:

```text
http://127.0.0.1:8000/docs
```

При запуске приложения в базе создаются тестовые роли, правила, mock business elements и пользователи.

## Таблицы авторизации

`users` - пользователи системы. В таблице хранится email, ФИО, хеш пароля, флаг `is_active` и даты создания/обновления. При удалении аккаунта пользователь не удаляется физически, а получает `is_active = False`.

`roles` - роли пользователей. В seed-данных есть `admin`, `manager`, `user`.

`user_roles` - связующая таблица many-to-many между пользователями и ролями. Один пользователь может иметь несколько ролей.

`business_elements` - бизнес-сущности, к которым выдаются права. В проекте это `products`, `orders`, `access_rules`. Реальные данные products/orders сделаны mock-списками в коде, но права проверяются через БД.

`access_role_rules` - правила доступа роли к бизнес-сущности. Одна запись связывает роль и `business_element`, а дальше хранит набор boolean-разрешений: чтение, создание, обновление, удаление.

`auth_tokens` - выданные JWT-токены. Здесь хранится `jti`, пользователь, срок жизни токена и `revoked_at`. При logout токен помечается как отозванный.

## Как работает доступ

После `/auth/login` пользователь получает JWT. В токене есть `sub` с id пользователя, `jti` токена и `exp`. На защищенных ручках зависимость читает Bearer token, проверяет подпись JWT, срок действия, наличие токена в `auth_tokens`, отсутствие `revoked_at` и активность пользователя.

Если токена нет или он невалидный, возвращается `401 Unauthorized`. Это значит, что система не смогла подтвердить личность пользователя.

Если пользователь авторизован, но у его роли нет нужного права, возвращается `403 Forbidden`. Это значит, что пользователь известен системе, но операция ему запрещена.

Для admin-ручек дополнительно проверяется роль `admin`. Для mock-view проверяются права из `access_role_rules`.

## Разница между правами

`read_permission` дает доступ к своим объектам. Для mock-объектов своим считается объект, где `owner_id == current_user.id`.

`read_all_permission` дает доступ ко всем объектам выбранного `business_element`. Например, менеджер или админ может видеть все products/orders, если это право включено.

`update_permission` дает право обновлять только свои объекты.

`update_all_permission` дает право обновлять любые объекты выбранного `business_element`.

`create_permission` дает право создавать объект. Для создания нет деления на свой/чужой объект, потому что новый объект сразу получает текущего пользователя как владельца.

`delete_permission` дает право удалять только свои объекты.

`delete_all_permission` дает право удалять любые объекты выбранного `business_element`.

## Тестовые пользователи

Seed-данные создают пользователей:

- `admin@example.com` / `admin12345` - роль `admin`.
- `manager@example.com` / `manager12345` - роль `manager`.
- `user@example.com` / `user12345` - роль `user`.

Если база уже была создана до добавления manager-пользователя, нужно пересоздать тестовую БД или добавить пользователя вручную, потому что seed запускается только если роли еще не созданы.

## Доступы по ролям

Admin:

- Может работать с `/admin/roles`.
- Может работать с `/admin/elements`.
- Может работать с `/admin/rules`.
- Может назначать и отзывать роли через `/admin/users/{user_id}/roles`.
- Может читать, создавать, обновлять и удалять mock products/orders.

Manager:

- Может читать все products.
- Может создавать products.
- Может обновлять все products.
- Может удалять свои products.
- Может читать все orders.
- Может обновлять свои orders.
- Не имеет доступа к `/admin/*`, потому что это ручки для роли `admin`.

User:

- Может читать все products.
- Может читать свои orders.
- Может создавать orders.
- Может обновлять свои orders.
- Может удалять свои orders.
- Не имеет доступа к `/admin/*`.

## Основные ручки

Auth:

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`
- `PATCH /auth/me`
- `DELETE /auth/me`

Admin:

- `GET /admin/roles`
- `POST /admin/roles`
- `PATCH /admin/roles/{role_id}`
- `DELETE /admin/roles/{role_id}`
- `GET /admin/elements`
- `POST /admin/elements`
- `PATCH /admin/elements/{element_id}`
- `DELETE /admin/elements/{element_id}`
- `GET /admin/rules`
- `POST /admin/rules`
- `PATCH /admin/rules/{rule_id}`
- `DELETE /admin/rules/{rule_id}`
- `POST /admin/users/{user_id}/roles`
- `DELETE /admin/users/{user_id}/roles/{role_id}`

Mock endpoints:

- `GET /business/products`
- `GET /business/products/{product_id}`
- `POST /business/products`
- `PATCH /business/products/{product_id}`
- `DELETE /business/products/{product_id}`
- `GET /business/orders`
- `GET /business/orders/{order_id}`
- `POST /business/orders`
- `PATCH /business/orders/{order_id}`
- `DELETE /business/orders/{order_id}`

## Manual testing

Регистрация:

```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"new@example.com","last_name":"New","first_name":"User","middle_name":null,"password":"password123","password_repeat":"password123"}'
```

Login:

```bash
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"user12345"}'
```

Сохранить токен:

```bash
TOKEN="paste_access_token_here"
```

Доступ без токена должен вернуть `401`:

```bash
curl -i http://127.0.0.1:8000/auth/me
```

Доступ с токеном, но без прав должен вернуть `403`. Например обычный user не может открыть admin API:

```bash
curl -i http://127.0.0.1:8000/admin/rules \
  -H "Authorization: Bearer $TOKEN"
```

Доступ администратора к API правил:

```bash
ADMIN_TOKEN="paste_admin_access_token_here"

curl -i http://127.0.0.1:8000/admin/rules \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

Проверка чтения orders для обычного user. Должны вернуться только заказы, где `owner_id` совпадает с id пользователя:

```bash
curl -i http://127.0.0.1:8000/business/orders \
  -H "Authorization: Bearer $TOKEN"
```

Logout:

```bash
curl -i -X POST http://127.0.0.1:8000/auth/logout \
  -H "Authorization: Bearer $TOKEN"
```

После logout старый токен должен перестать работать и защищенные ручки должны вернуть `401`.

Мягкое удаление пользователя:

```bash
curl -i -X DELETE http://127.0.0.1:8000/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

Повторный login удаленного пользователя должен вернуть ошибку `400` с сообщением `Аккаунт деактивирован`:

```bash
curl -i -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"user12345"}'
```
