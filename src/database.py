import psycopg2
import json
import logging
from datetime import datetime
from config import Config

logger = logging.getLogger(__name__)


class Database:
    """Создаем класс для работы с базой данных PostgreSQL """

    def __init__(self):
        self.connection = None
        self.connect()
        self.init_tables()

    def connect(self):
        """Создаем подключение к PostgreSQL базе данных с использованием настроек из сonfig"""
        try:
            self.connection = psycopg2.connect(**Config.DB_CONFIG)
            self.connection.autocommit = True  # Автоматическое подтверждение транзакций
            logger.info("✅ PostgreSQL подключена успешно")
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к PostgreSQL: {e}")
            raise

    def init_tables(self):
        """Создаем таблицы в базе данных"""
        try:
            with self.connection.cursor() as cursor:
                # Таблица пользователей бота - хранит основную информацию о пользователях
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,                    -- Уникальный идентификатор пользователя в БД
                        vk_id INTEGER UNIQUE NOT NULL,           -- ID пользователя ВКонтакте
                        first_name VARCHAR(100) NOT NULL,        -- Имя пользователя
                        last_name VARCHAR(100) NOT NULL,         -- Фамилия пользователя
                        city VARCHAR(100),                       -- Город пользователя
                        age INTEGER,                             -- Возраст пользователя
                        sex INTEGER,                             -- Пол пользователя (1-жен, 2-муж)
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- Дата регистрации в боте
                    )
                """)

                # Таблица избранных - хранит пользователей, добавленных в избранное
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS favorites (
                        id SERIAL PRIMARY KEY,                    -- Уникальный идентификатор записи
                        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,  -- ID пользователя бота
                        favorite_vk_id INTEGER NOT NULL,         -- ID избранного пользователя ВКонтакте
                        favorite_data JSONB,                     -- JSON с полными данными избранного пользователя
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- Дата добавления в избранное
                        UNIQUE(user_id, favorite_vk_id)          -- Уникальная пара пользователь-избранный
                    )
                """)

                # Таблица черного списка - хранит пользователей, добавленных в черный список
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS blacklist (
                        id SERIAL PRIMARY KEY,                    -- Уникальный идентификатор записи
                        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,  -- ID пользователя бота
                        blocked_vk_id INTEGER NOT NULL,          -- ID заблокированного пользователя ВКонтакте
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- Дата добавления в черный список
                        UNIQUE(user_id, blocked_vk_id)           -- Уникальная пара пользователь-заблокированный
                    )
                """)

                # Таблица поисковых сессий - хранит результаты поиска и текущую позицию
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS search_sessions (
                        id SERIAL PRIMARY KEY,                    -- Уникальный идентификатор сессии
                        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,  -- ID пользователя бота
                        search_results JSONB,                    -- JSON с результатами поиска пользователей
                        current_index INTEGER DEFAULT 0,         -- Текущий индекс просматриваемого кандидата
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- Дата создания сессии
                        UNIQUE(user_id)                          -- Одна активная сессия на пользователя
                    )
                """)

            logger.info("✅ Таблицы инициализированы")
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации таблиц: {e}")
            raise

    def get_or_create_user(self, vk_id, user_data):
        """Здесь получаем существующего пользователя из БД или создаем нового"""
        try:
            with self.connection.cursor() as cursor:
                # Поиск пользователя по VK ID
                cursor.execute('SELECT * FROM users WHERE vk_id = %s', (vk_id,))
                user = cursor.fetchone()

                if user:
                    return {'id': user[0], 'vk_id': user[1]}  # Возвращаем существующего пользователя

                # Создаем нового пользователя
                age = self._calculate_age(user_data.get('bdate'))  # Расчет возраста из даты рождения
                city = user_data.get('city', {}).get('title')      # Получение названия города

                cursor.execute('''
                    INSERT INTO users (vk_id, first_name, last_name, city, age, sex)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id, vk_id
                ''', (vk_id, user_data.get('first_name', ''), user_data.get('last_name', ''),
                      city, age, user_data.get('sex')))

                result = cursor.fetchone()
                return {'id': result[0], 'vk_id': result[1]}  # Возвращаем ID нового пользователя

        except Exception as e:
            logger.error(f"❌ Ошибка в get_or_create_user: {e}")
            return None

    def save_search_session(self, user_id, search_results):
        """Здесь сохраняем или обновляем поиск пользователя"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('''
                    INSERT INTO search_sessions (user_id, search_results, current_index)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (user_id) 
                    DO UPDATE SET 
                        search_results = EXCLUDED.search_results,  -- Обновляем результаты поиска
                        current_index = EXCLUDED.current_index     -- Сбрасываем индекс на 0
                ''', (user_id, json.dumps(search_results), 0))
                return True
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения поисковой сессии: {e}")
            return False

    def get_next_search_result(self, user_id):
        """Здесь получаем следующего кандидата из поиска"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('''
                    SELECT search_results, current_index 
                    FROM search_sessions 
                    WHERE user_id = %s
                ''', (user_id,))

                session = cursor.fetchone()
                if not session:
                    return None

                # Обработаем разные типы данных результатов поиска
                search_results_data = session[0]

                if isinstance(search_results_data, (str, bytes, bytearray)):
                    # Если данные в формате JSON строки - преобразуем в список
                    search_results = json.loads(search_results_data)
                elif isinstance(search_results_data, list):
                    # Если данные уже в формате списка - используем как есть
                    search_results = search_results_data
                else:
                    logger.error(f"❌ Неподдерживаемый тип данных: {type(search_results_data)}")
                    return None

                current_index = session[1]  # Текущая позиция в результатах поиска

                # Здесь проверяем достижения конца списка поиска кандидатов
                if current_index >= len(search_results):
                    return None

                result = search_results[current_index]  # Получаем текущего кандидата

                # Обновляем индекс для следующего запроса
                cursor.execute('''
                    UPDATE search_sessions 
                    SET current_index = %s 
                    WHERE user_id = %s
                ''', (current_index + 1, user_id))

                return result

        except Exception as e:
            logger.error(f"❌ Ошибка получения следующего результата: {e}")
            return None

    def add_favorite(self, user_id, favorite_vk_id, favorite_data):
        """Здесь логика для добавления пользователя в избранное"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('''
                    INSERT INTO favorites (user_id, favorite_vk_id, favorite_data)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (user_id, favorite_vk_id) DO NOTHING  -- Игнорируем дубликаты
                ''', (user_id, favorite_vk_id, json.dumps(favorite_data)))
                return cursor.rowcount > 0  # True если добавлен, False если уже существует
        except Exception as e:
            logger.error(f"❌ Ошибка добавления в избранное: {e}")
            return False

    def add_blacklist(self, user_id, blocked_vk_id):
        """Здесь логика для добавления пользователя в черный список"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('''
                    INSERT INTO blacklist (user_id, blocked_vk_id)
                    VALUES (%s, %s)
                    ON CONFLICT (user_id, blocked_vk_id) DO NOTHING  -- Игнорируем дубликаты
                ''', (user_id, blocked_vk_id))
                return True
        except Exception as e:
            logger.error(f"❌ Ошибка добавления в черный список: {e}")
            return False

    def get_favorites(self, user_id):
        """Здесь логика для получения списока избранных пользователей"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('''
                    SELECT favorite_data 
                    FROM favorites 
                    WHERE user_id = %s 
                    ORDER BY created_at DESC  -- Сначала новые добавления
                ''', (user_id,))

                favorites = []
                for row in cursor.fetchall():
                    try:
                        if isinstance(row[0], (str, bytes, bytearray)):
                            # Если данные в формате JSON - преобразуем в объект
                            favorites.append(json.loads(row[0]))
                        else:
                            # Если данные уже в формате объекта - используем как есть
                            favorites.append(row[0])
                    except Exception as e:
                        logger.error(f"❌ Ошибка парсинга избранного: {e}")
                        continue

                return favorites
        except Exception as e:
            logger.error(f"❌ Ошибка получения избранных: {e}")
            return []

    def is_blacklisted(self, user_id, target_vk_id):
        """Здесь логика проверки находится ли пользователь в черном списке"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('''
                    SELECT 1 FROM blacklist 
                    WHERE user_id = %s AND blocked_vk_id = %s
                ''', (user_id, target_vk_id))
                return cursor.fetchone() is not None  # True если найден в черном списке
        except Exception as e:
            logger.error(f"❌ Ошибка проверки черного списка: {e}")
            return False

    def reset_search_session(self, user_id):
        """Здесь логика очистки (сброса) результатов поиска пользователя (удаляем результаты поиска)"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('DELETE FROM search_sessions WHERE user_id = %s', (user_id,))
                return True
        except Exception as e:
            logger.error(f"❌ Ошибка сброса поисковой сессии: {e}")
            return False

    def _calculate_age(self, bdate):
        """Здесь логика рассчета возраста на основе даты рождения в формате 'dd.mm.yyyy'"""
        if not bdate or len(bdate.split('.')) < 3:
            return None  # Если неполная дата рождения
        try:
            birth_date = datetime.strptime(bdate, '%d.%m.%Y')
            today = datetime.today()
            # Расчет возраста с учетом месяца и дня рождения
            return today.year - birth_date.year - (
                    (today.month, today.day) < (birth_date.month, birth_date.day)
            )
        except:
            return None  # Ошибка парсинга даты

    def close(self):
        """Закрываем соединение с базой данных"""
        if self.connection:
            self.connection.close()