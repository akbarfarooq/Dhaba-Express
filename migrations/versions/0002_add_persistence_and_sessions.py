"""Add persistent bonuses and sessions."""

from alembic import op
import sqlalchemy as sa
import sqlmodel

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user", sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("user", sa.Column("locked_until", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=True))

    op.create_table('dishphoto',
        sa.Column('dish_id', sa.Integer(), nullable=False),
        sa.Column('media_type', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['dish_id'], ['dish.id'], ),
        sa.PrimaryKeyConstraint('dish_id')
    )

    op.create_table('chatmessage',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('order_id', sa.Integer(), nullable=False),
        sa.Column('author', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('text', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('created_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(['order_id'], ['order.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('chatmessage', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_chatmessage_order_id'), ['order_id'], unique=False)

    op.create_table('refreshsession',
        sa.Column('digest', sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('expires_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
        sa.PrimaryKeyConstraint('digest')
    )
    with op.batch_alter_table('refreshsession', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_refreshsession_expires_at'), ['expires_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_refreshsession_user_id'), ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_table('refreshsession')
    op.drop_table('chatmessage')
    op.drop_table('dishphoto')
    op.drop_column("user", "locked_until")
    op.drop_column("user", "failed_attempts")
