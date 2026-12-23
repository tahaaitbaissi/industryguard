-- One database per service. The services own their schemas; no cross-database query.
CREATE DATABASE identitydb;
CREATE DATABASE assetdb;
CREATE DATABASE ingestiondb;
CREATE DATABASE inferencedb;
CREATE DATABASE alertdb;
CREATE DATABASE maintenancedb;
CREATE DATABASE notificationdb;
CREATE DATABASE modelregistrydb;
CREATE DATABASE driftdb;

GRANT ALL PRIVILEGES ON DATABASE identitydb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE assetdb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE ingestiondb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE inferencedb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE alertdb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE maintenancedb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE notificationdb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE modelregistrydb TO industryguard;
GRANT ALL PRIVILEGES ON DATABASE driftdb TO industryguard;
