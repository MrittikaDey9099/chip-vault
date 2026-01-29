-- Initialize additional databases and users if needed
CREATE DATABASE chipvault_test_db;
GRANT ALL PRIVILEGES ON DATABASE chipvault_test_db TO chipvault_user;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Set up additional configurations
ALTER DATABASE chipvault_db SET timezone TO 'UTC';