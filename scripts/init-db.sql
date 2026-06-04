-- ============================================================================
-- PostgreSQL Initialization Script for AI Chat Backend
-- ============================================================================
-- This script runs once when PostgreSQL container starts
-- It's safe to re-run on subsequent starts

-- ============================================================================
-- Create Extensions
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- ============================================================================
-- Create Schema
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS public;

-- Set search path
SET search_path TO public;

-- ============================================================================
-- Create Indexes for Common Queries
-- ============================================================================
-- These will be used by Alembic migrations if they don't exist

-- ============================================================================
-- Create Initial Views (Optional)
-- ============================================================================
-- For future aggregate queries over sessions and messages

-- ============================================================================
-- Set Permissions
-- ============================================================================
-- Ensure the database user has proper permissions
GRANT USAGE ON SCHEMA public TO postgres;
GRANT CREATE ON SCHEMA public TO postgres;

-- ============================================================================
-- Database Initialization Complete
-- ============================================================================
-- All tables will be created by Alembic migrations
-- This script just sets up the database and extensions

SELECT 'Database initialization complete' as status;
