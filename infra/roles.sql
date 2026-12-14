\getenv app_password PGPASSWORD
CREATE ROLE nova_app LOGIN PASSWORD :'app_password';
CREATE DATABASE novamarket;
REVOKE ALL ON DATABASE novamarket FROM PUBLIC;
GRANT CONNECT ON DATABASE novamarket TO nova_app;
