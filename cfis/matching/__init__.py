"""
Algorithmic facial matching and similarity scoring matrix module for CFIS.
"""

from cfis.matching.matcher import (
    BaseMatcher,
    HybridCompositeMatcher,
    PixelHistogramMatcher,
    SimilarityMatrixAnalyzer,
    SliceFeatureMatcher,
)

__all__ = [
    "BaseMatcher",
    "SliceFeatureMatcher",
    "PixelHistogramMatcher",
    "HybridCompositeMatcher",
    "SimilarityMatrixAnalyzer",
]
