"""Pipeline state tracking database."""

from datetime import datetime
from pathlib import Path
from sqlalchemy import create_engine, Column, String, DateTime, Boolean, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()


class ProcessedItem(Base):
    """Track items processed through pipeline stages."""
    
    __tablename__ = 'processed_items'
    
    # Primary key
    item_id = Column(String, primary_key=True)  # bookmark_id, task_id, etc.
    source = Column(String, nullable=False)  # raindrop, ticktick, etc.
    
    # Item metadata
    title = Column(String)
    url = Column(String)
    doc_hash = Column(String)
    
    # Pipeline stages
    scraped = Column(Boolean, default=False)
    scraped_at = Column(DateTime)
    scraped_file_path = Column(String)
    
    chunked = Column(Boolean, default=False)
    chunked_at = Column(DateTime)
    chunk_count = Column(Integer)
    
    vectorized = Column(Boolean, default=False)
    vectorized_at = Column(DateTime)
    index_path = Column(String)  # Path to vector index file
    
    # Timestamps
    first_seen = Column(DateTime, default=datetime.now)
    last_updated = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class PipelineDB:
    """Database for tracking pipeline processing state."""
    
    def __init__(self, db_path: str = "data/pipeline.db"):
        """Initialize database connection."""
        db_file = Path(db_path)
        db_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
    
    def mark_scraped(self, item_id: str, source: str, title: str = None, 
                     url: str = None, doc_hash: str = None, file_path: str = None):
        """Mark item as scraped."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        
        if not item:
            item = ProcessedItem(item_id=item_id, source=source)
            self.session.add(item)
        
        item.title = title
        item.url = url
        item.doc_hash = doc_hash
        item.scraped = True
        item.scraped_at = datetime.now()
        item.scraped_file_path = file_path
        
        self.session.commit()
    
    def mark_chunked(self, item_id: str, chunk_count: int):
        """Mark item as chunked."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        if item:
            item.chunked = True
            item.chunked_at = datetime.now()
            item.chunk_count = chunk_count
            self.session.commit()
    
    def mark_vectorized(self, item_id: str, index_path: str = None):
        """Mark item as vectorized."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        if item:
            item.vectorized = True
            item.vectorized_at = datetime.now()
            item.index_path = index_path
            self.session.commit()
    
    def is_scraped(self, item_id: str) -> bool:
        """Check if item was scraped."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        return item.scraped if item else False
    
    def is_chunked(self, item_id: str) -> bool:
        """Check if item was chunked."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        return item.chunked if item else False
    
    def is_vectorized(self, item_id: str) -> bool:
        """Check if item was vectorized."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        return item.vectorized if item else False
    
    def get_index_path(self, item_id: str) -> str:
        """Get index path for item."""
        item = self.session.query(ProcessedItem).filter_by(item_id=item_id).first()
        return item.index_path if item else None
    
    def get_unprocessed(self, source: str, stage: str = 'scraped'):
        """Get items that need processing at given stage."""
        query = self.session.query(ProcessedItem).filter_by(source=source)
        
        if stage == 'scraped':
            return query.filter_by(scraped=False).all()
        elif stage == 'chunked':
            return query.filter_by(scraped=True, chunked=False).all()
        elif stage == 'vectorized':
            return query.filter_by(chunked=True, vectorized=False).all()
        
        return []
    
    def get_stats(self, source: str = None):
        """Get processing statistics."""
        query = self.session.query(ProcessedItem)
        if source:
            query = query.filter_by(source=source)
        
        total = query.count()
        scraped = query.filter_by(scraped=True).count()
        chunked = query.filter_by(chunked=True).count()
        vectorized = query.filter_by(vectorized=True).count()
        
        return {
            'total': total,
            'scraped': scraped,
            'chunked': chunked,
            'vectorized': vectorized
        }
    
    def close(self):
        """Close database connection."""
        self.session.close()
