"""Spending Analyzer Agent (CrewAI-based).

This agent analyzes spending patterns, detects anomalies, and generates
trend reports. It aggregates transactions by category, calculates statistics,
and creates visualizations using MCP tools.

Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.2, 4.3, 4.4, 4.5
"""

import logging
import statistics
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict

from src.models.financial_models import (
    CategorizedTransaction,
    SpendingStats,
    Anomaly,
    AnomalyEvaluationMetrics,
    AnalysisReport,
    TransactionCategory,
    RecurringTransaction,
)
from src.tools.mcp_tools import VisualizationTool, MCPToolError
from src.utils.state_manager import StateManager
from src.utils.callback_monitor import CallbackMonitor
from src.utils.a2a_protocol import A2AProtocolHandler

try:
    from sklearn.ensemble import IsolationForest
except ImportError:
    IsolationForest = None


logger = logging.getLogger(__name__)


class IsolationForestAnomalyDetector:
    """Isolation Forest detector for unusual transaction patterns."""

    def __init__(self, min_transactions: int = 6, contamination: float = 0.15, n_estimators: int = 20):
        self.min_transactions = min_transactions
        self.contamination = contamination
        self.n_estimators = n_estimators

    def detect(self, transactions: List[CategorizedTransaction]) -> List[Anomaly]:
        if len(transactions) < self.min_transactions:
            return []

        amounts = [txn.normalized_amount_usd for txn in transactions]
        if self._has_uniform_amounts(amounts):
            return []

        if IsolationForest is None:
            logger.warning("Isolation Forest dependencies unavailable")
            return []

        categories = list(TransactionCategory)
        features = self._build_features(transactions, categories)
        model = IsolationForest(
            random_state=42,
            contamination=min(self.contamination, 0.5),
            n_estimators=self.n_estimators
        )

        try:
            predictions = model.fit_predict(features)
            scores = model.score_samples(features)
        except Exception as e:
            logger.warning(f"Isolation Forest anomaly detection failed: {str(e)}")
            return []

        category_averages = self._category_averages(transactions)
        anomalies = []

        for txn, prediction, score in zip(transactions, predictions, scores):
            if prediction != -1:
                continue

            category_average = category_averages.get(txn.category, txn.normalized_amount_usd)
            deviation_percentage = self._deviation_percentage(txn.normalized_amount_usd, category_average)
            severity = self._severity_from_score(score, deviation_percentage)
            confidence = self._confidence_from_score(score)

            anomalies.append(Anomaly(
                transaction=txn,
                deviation_percentage=deviation_percentage,
                reason=(
                    f"Isolation Forest detected an unusual {txn.category.value.lower()} transaction "
                    f"with amount {txn.normalized_amount_usd:.2f} USD-normalized compared with typical "
                    f"category spending of {category_average:.2f} USD-normalized"
                ),
                severity=severity,
                detection_method="isolation_forest",
                anomaly_score=round(float(score), 4),
                model_confidence=confidence
            ))

        return anomalies

    def _build_features(
        self,
        transactions: List[CategorizedTransaction],
        categories: List[TransactionCategory]
    ) -> List[List[float]]:
        features = []

        for txn in transactions:
            category_features = [1.0 if txn.category == category else 0.0 for category in categories]
            features.append([float(txn.normalized_amount_usd)] + category_features)

        return features

    def _category_averages(
        self,
        transactions: List[CategorizedTransaction]
    ) -> Dict[TransactionCategory, float]:
        category_amounts = defaultdict(list)

        for txn in transactions:
            category_amounts[txn.category].append(txn.normalized_amount_usd)

        return {
            category: statistics.mean(amounts)
            for category, amounts in category_amounts.items()
        }

    def _deviation_percentage(self, amount: float, baseline: float) -> float:
        if baseline <= 0:
            return 0.0

        return ((amount - baseline) / baseline) * 100

    def _has_uniform_amounts(self, amounts: List[float]) -> bool:
        if len(amounts) < 2:
            return True

        mean_amount = statistics.mean(amounts)
        if mean_amount <= 0:
            return True

        try:
            relative_stdev = statistics.stdev(amounts) / mean_amount
        except statistics.StatisticsError:
            return True

        return relative_stdev < 0.15

    def _confidence_from_score(self, score: float) -> float:
        confidence = min(1.0, max(0.0, abs(float(score)) * 2.0))
        return round(confidence, 2)

    def _severity_from_score(self, score: float, deviation_percentage: float) -> str:
        if abs(deviation_percentage) >= 200 or score < -0.20:
            return "high"
        if abs(deviation_percentage) >= 100 or score < -0.10:
            return "medium"
        return "low"


class SpendingAnalyzerAgent:
    """CrewAI-based agent for spending analysis.
    
    Analyzes categorized transactions to identify spending patterns,
    detect anomalies, and generate comprehensive reports with visualizations.
    
    Attributes:
        state_manager: Shared state manager for retrieving/storing data
        callback_monitor: Monitor for logging agent lifecycle events
        a2a_handler: A2A protocol handler for agent communication
        visualization_tool: MCP tool for generating charts
        agent_name: Name identifier for this agent
    """
    
    def __init__(
        self,
        state_manager: StateManager,
        callback_monitor: CallbackMonitor,
        a2a_handler: A2AProtocolHandler,
        visualization_tool: Optional[VisualizationTool] = None
    ):
        """Initialize the Spending Analyzer Agent.
        
        Args:
            state_manager: StateManager instance for shared state
            callback_monitor: CallbackMonitor for logging
            a2a_handler: A2AProtocolHandler for agent communication
            visualization_tool: Optional visualization tool (creates default if None)
        """
        self.state_manager = state_manager
        self.callback_monitor = callback_monitor
        self.a2a_handler = a2a_handler
        self.visualization_tool = visualization_tool or VisualizationTool()
        self.anomaly_detector = IsolationForestAnomalyDetector()
        self.agent_name = "SpendingAnalyzerAgent"
    
    def aggregate_by_category(
        self,
        transactions: List[CategorizedTransaction]
    ) -> Dict[TransactionCategory, List[CategorizedTransaction]]:
        """Aggregate transactions by category.
        
        Groups transactions by their assigned category for analysis.
        
        Args:
            transactions: List of categorized transactions
            
        Returns:
            Dictionary mapping categories to transaction lists
            
        Requirements: 3.1
        """
        aggregated = defaultdict(list)
        
        for txn in transactions:
            aggregated[txn.category].append(txn)
        
        return dict(aggregated)

    def calculate_statistics(
        self,
        transactions: List[CategorizedTransaction]
    ) -> SpendingStats:
        """Calculate spending statistics for transactions.
        
        Computes totals, averages, and counts per category, and identifies
        top merchants by spending.
        
        Args:
            transactions: List of categorized transactions
            
        Returns:
            SpendingStats object with aggregated statistics
            
        Requirements: 3.2
        """
        if not transactions:
            # Return empty stats for no transactions
            return SpendingStats(
                period_start=datetime.now(),
                period_end=datetime.now(),
                total_spending=0.0,
                category_totals={},
                category_averages={},
                transaction_counts={},
                top_merchants=[]
            )
        
        # Determine period
        dates = [txn.date for txn in transactions]
        period_start = min(dates)
        period_end = max(dates)
        
        # Aggregate by category
        aggregated = self.aggregate_by_category(transactions)
        
        # Calculate category statistics
        category_totals = {}
        category_averages = {}
        transaction_counts = {}
        
        for category, txns in aggregated.items():
            amounts = [txn.normalized_amount_usd for txn in txns]
            category_totals[category] = sum(amounts)
            category_averages[category] = sum(amounts) / len(amounts)
            transaction_counts[category] = len(txns)
        
        # Calculate total spending
        total_spending = sum(category_totals.values())
        
        # Find top merchants
        merchant_totals = defaultdict(float)
        for txn in transactions:
            if txn.merchant:
                merchant_totals[txn.merchant] += txn.normalized_amount_usd
        
        top_merchants = sorted(
            merchant_totals.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]  # Top 10 merchants
        
        return SpendingStats(
            period_start=period_start,
            period_end=period_end,
            total_spending=total_spending,
            category_totals=category_totals,
            category_averages=category_averages,
            transaction_counts=transaction_counts,
            top_merchants=top_merchants
        )
    
    def _anomaly_strength(self, anomaly: Anomaly) -> float:
        severity_weight = {
            "high": 1.0,
            "medium": 0.75,
            "low": 0.4,
        }.get(anomaly.severity, 0.4)
        confidence = max(0.0, min(1.0, float(anomaly.model_confidence or 0.0)))
        deviation_component = min(1.0, abs(float(anomaly.deviation_percentage or 0.0)) / 100.0)
        return round((severity_weight * 0.4) + (confidence * 0.35) + (deviation_component * 0.25), 4)

    def _prefer_anomaly(self, current: Optional[Anomaly], candidate: Anomaly) -> Anomaly:
        if current is None:
            return candidate
        current_rank = 1 if current.detection_method == "isolation_forest" else 0
        candidate_rank = 1 if candidate.detection_method == "isolation_forest" else 0
        current_key = (self._anomaly_strength(current), current_rank, abs(current.deviation_percentage))
        candidate_key = (self._anomaly_strength(candidate), candidate_rank, abs(candidate.deviation_percentage))
        return candidate if candidate_key > current_key else current

    def _keep_anomaly(self, anomaly: Anomaly) -> bool:
        confidence = float(anomaly.model_confidence or 0.0)
        deviation_percentage = float(anomaly.deviation_percentage or 0.0)
        deviation = abs(deviation_percentage)

        if deviation_percentage < 0:
            if anomaly.severity == "high":
                return confidence >= 0.95 and deviation >= 94.0
            if anomaly.severity == "medium":
                return confidence >= 0.9 and deviation >= 100.0
            return confidence >= 0.9 and deviation >= 110.0

        if anomaly.severity == "high":
            return confidence >= 0.85 and deviation >= 80.0
        if anomaly.severity == "medium":
            return confidence >= 0.8 and deviation >= 70.0
        return confidence >= 0.75 and deviation >= 60.0

    def _stabilize_anomalies(self, anomalies: List[Anomaly]) -> List[Anomaly]:
        filtered = [anomaly for anomaly in anomalies if self._keep_anomaly(anomaly)]
        severity_order = {"high": 0, "medium": 1, "low": 2}
        filtered.sort(
            key=lambda anomaly: (
                severity_order.get(anomaly.severity, 3),
                -self._anomaly_strength(anomaly),
                -abs(anomaly.deviation_percentage),
            )
        )
        return filtered[:20]

    def evaluate_anomalies(
        self,
        transactions: List[CategorizedTransaction],
        anomalies: List[Anomaly],
    ) -> Optional[AnomalyEvaluationMetrics]:
        labeled_transactions = [
            txn for txn in transactions
            if txn.is_anomaly_ground_truth is not None
        ]
        if not labeled_transactions:
            return None

        predicted_ids = {anomaly.transaction.id for anomaly in anomalies}
        true_positive = sum(
            1 for txn in labeled_transactions
            if txn.is_anomaly_ground_truth and txn.id in predicted_ids
        )
        true_negative = sum(
            1 for txn in labeled_transactions
            if not txn.is_anomaly_ground_truth and txn.id not in predicted_ids
        )
        false_positive = sum(
            1 for txn in labeled_transactions
            if not txn.is_anomaly_ground_truth and txn.id in predicted_ids
        )
        false_negative = sum(
            1 for txn in labeled_transactions
            if txn.is_anomaly_ground_truth and txn.id not in predicted_ids
        )

        total = len(labeled_transactions)
        accuracy = (true_positive + true_negative) / total if total else 0.0
        precision = true_positive / (true_positive + false_positive) if (true_positive + false_positive) else 0.0
        recall = true_positive / (true_positive + false_negative) if (true_positive + false_negative) else 0.0
        f1_score = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

        return AnomalyEvaluationMetrics(
            ground_truth_count=sum(1 for txn in labeled_transactions if txn.is_anomaly_ground_truth),
            predicted_count=len(predicted_ids),
            accuracy=round(accuracy, 4),
            precision=round(precision, 4),
            recall=round(recall, 4),
            f1_score=round(f1_score, 4),
            false_positives=false_positive,
            false_negatives=false_negative,
        )


    def detect_anomalies(
        self,
        transactions: List[CategorizedTransaction],
        deviation_threshold: float = 2.0
    ) -> List[Anomaly]:
        """Detect spending anomalies using Isolation Forest and statistical fallback.

        Identifies transactions that look unusual from amount and category
        patterns, then supplements results with standard deviation analysis.

        Args:
            transactions: List of categorized transactions
            deviation_threshold: Number of standard deviations for anomaly (default: 2.0)

        Returns:
            List of detected anomalies

        Requirements: 4.1, 4.2, 4.3
        """
        anomalies_by_id = {}

        for anomaly in self.anomaly_detector.detect(transactions):
            anomalies_by_id[anomaly.transaction.id] = self._prefer_anomaly(
                anomalies_by_id.get(anomaly.transaction.id),
                anomaly,
            )

        for anomaly in self._detect_statistical_anomalies(transactions, deviation_threshold):
            anomalies_by_id[anomaly.transaction.id] = self._prefer_anomaly(
                anomalies_by_id.get(anomaly.transaction.id),
                anomaly,
            )

        anomalies = self._stabilize_anomalies(list(anomalies_by_id.values()))
        return anomalies

    def _detect_statistical_anomalies(
        self,
        transactions: List[CategorizedTransaction],
        deviation_threshold: float = 2.0
    ) -> List[Anomaly]:
        anomalies = []
        aggregated = self.aggregate_by_category(transactions)

        for category, txns in aggregated.items():
            if len(txns) < 3:
                continue

            amounts = [txn.normalized_amount_usd for txn in txns]
            mean_amount = statistics.mean(amounts)

            try:
                stdev_amount = statistics.stdev(amounts)
            except statistics.StatisticsError:
                continue

            if stdev_amount < 0.01:
                continue

            for txn in txns:
                deviation = abs(txn.normalized_amount_usd - mean_amount) / stdev_amount

                if deviation > deviation_threshold:
                    deviation_percentage = ((txn.normalized_amount_usd - mean_amount) / mean_amount) * 100

                    if deviation > 3.0:
                        severity = "high"
                    elif deviation > 2.5:
                        severity = "medium"
                    else:
                        severity = "low"

                    anomaly = Anomaly(
                        transaction=txn,
                        deviation_percentage=deviation_percentage,
                        reason=f"Transaction amount {txn.normalized_amount_usd:.2f} USD-normalized deviates {deviation:.1f} standard deviations from category average {mean_amount:.2f} USD-normalized",
                        severity=severity,
                        detection_method="statistical_deviation",
                        anomaly_score=round(float(deviation), 4),
                        model_confidence=min(1.0, round(float(deviation / max(deviation_threshold, 0.01)), 2))
                    )
                    anomalies.append(anomaly)

        return anomalies

    def detect_recurring_transactions(
        self,
        transactions: List[CategorizedTransaction]
    ) -> List[RecurringTransaction]:
        grouped = defaultdict(list)

        for txn in transactions:
            label = txn.merchant or txn.description
            normalized_label = ''.join(char.lower() for char in label if char.isalnum() or char.isspace()).strip()
            key = (normalized_label, txn.category)
            grouped[key].append(txn)

        recurring_items = []
        subscription_keywords = {
            'subscription', 'membership', 'netflix', 'spotify', 'prime',
            'youtube', 'apple', 'google', 'cloud', 'gym', 'music', 'streaming'
        }

        for (label, category), txns in grouped.items():
            if len(txns) < 2:
                continue

            ordered = sorted(txns, key=lambda txn: txn.date)
            amounts = [txn.normalized_amount_usd for txn in ordered]
            average_amount = statistics.mean(amounts)
            if average_amount <= 0:
                continue

            amount_variance = max(abs(amount - average_amount) for amount in amounts) / average_amount
            day_gaps = [
                (ordered[index].date - ordered[index - 1].date).days
                for index in range(1, len(ordered))
            ]
            average_gap = statistics.mean(day_gaps) if day_gaps else 0
            is_weekly = 5 <= average_gap <= 9
            is_monthly = 25 <= average_gap <= 35
            is_regular = amount_variance <= 0.20 and (is_weekly or is_monthly)
            merchant_text = f"{label} {' '.join(txn.description.lower() for txn in ordered[:3])}"
            is_subscription = any(keyword in merchant_text for keyword in subscription_keywords)

            if not (is_regular or is_subscription):
                continue

            frequency = 'monthly' if is_monthly else 'weekly' if is_weekly else 'recurring'
            next_expected_date = ordered[-1].date + timedelta(days=round(average_gap)) if average_gap else None
            confidence = 0.55
            if is_regular:
                confidence += 0.25
            if is_subscription:
                confidence += 0.15
            if len(txns) >= 3:
                confidence += 0.05

            recurring_items.append(RecurringTransaction(
                merchant=ordered[0].merchant or ordered[0].description,
                description=ordered[0].description,
                category=category,
                average_amount=round(average_amount, 2),
                occurrences=len(txns),
                frequency=frequency,
                next_expected_date=next_expected_date,
                is_subscription=is_subscription,
                confidence=min(1.0, confidence)
            ))

        recurring_items.sort(key=lambda item: (not item.is_subscription, -item.average_amount))
        return recurring_items

    def generate_visualizations(
        self,
        stats: SpendingStats
    ) -> Dict[str, str]:
        """Generate visualizations for spending data.
        
        Creates charts using the Visualization MCP tool to represent
        spending patterns visually.
        
        Args:
            stats: SpendingStats object with aggregated data
            
        Returns:
            Dictionary mapping chart names to chart data
            
        Requirements: 3.4
        """
        visualizations = {}
        
        # Generate category spending bar chart
        try:
            category_data = {
                cat.value: amount
                for cat, amount in stats.category_totals.items()
            }
            
            if category_data:
                result = self.visualization_tool.execute(
                    data=category_data,
                    chart_type='bar',
                    title='Spending by Category'
                )
                visualizations['category_spending'] = result['chart_data']
        except MCPToolError as e:
            logger.warning(f"Failed to generate category spending chart: {str(e)}")
            visualizations['category_spending'] = "Chart generation failed"
        
        # Generate top merchants pie chart
        try:
            if stats.top_merchants:
                merchant_data = {
                    merchant: amount
                    for merchant, amount in stats.top_merchants[:5]  # Top 5
                }
                
                if merchant_data:
                    result = self.visualization_tool.execute(
                        data=merchant_data,
                        chart_type='pie',
                        title='Top 5 Merchants'
                    )
                    visualizations['top_merchants'] = result['chart_data']
        except MCPToolError as e:
            logger.warning(f"Failed to generate top merchants chart: {str(e)}")
            visualizations['top_merchants'] = "Chart generation failed"
        
        return visualizations
    
    def _calculate_monthly_trends(
        self,
        transactions: List[CategorizedTransaction]
    ) -> Dict[str, Dict[TransactionCategory, float]]:
        """Calculate monthly spending trends by category.
        
        Args:
            transactions: List of categorized transactions
            
        Returns:
            Dictionary mapping month strings to category totals
        """
        monthly_data = defaultdict(lambda: defaultdict(float))
        
        for txn in transactions:
            month_key = txn.date.strftime("%Y-%m")
            monthly_data[month_key][txn.category] += txn.normalized_amount_usd
        
        # Convert to regular dict
        return {
            month: dict(categories)
            for month, categories in monthly_data.items()
        }
    
    def analyze(
        self,
        transactions: List[CategorizedTransaction]
    ) -> AnalysisReport:
        """Orchestrate complete spending analysis.
        
        Performs comprehensive analysis including statistics calculation,
        anomaly detection, trend analysis, and visualization generation.
        
        Args:
            transactions: List of categorized transactions
            
        Returns:
            AnalysisReport with complete analysis results
            
        Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.2, 4.3, 4.4, 4.5
        """
        start_time = datetime.now()
        
        # Log agent start
        self.callback_monitor.on_agent_start(
            self.agent_name,
            {"transaction_count": len(transactions)}
        )
        
        try:
            logger.info(f"Analyzing {len(transactions)} transactions")
            
            # Calculate statistics
            logger.info("Calculating spending statistics")
            stats = self.calculate_statistics(transactions)
            
            # Detect anomalies
            logger.info("Detecting spending anomalies")
            anomalies = self.detect_anomalies(transactions)
            anomaly_evaluation = self.evaluate_anomalies(transactions, anomalies)
            logger.info(f"Detected {len(anomalies)} anomalies")

            # Calculate monthly trends
            logger.info("Calculating monthly trends")
            monthly_trends = self._calculate_monthly_trends(transactions)

            logger.info("Detecting recurring transactions and subscriptions")
            recurring_transactions = self.detect_recurring_transactions(transactions)

            # Generate visualizations
            logger.info("Generating visualizations")
            visualizations = self.generate_visualizations(stats)
            
            # Create analysis report
            report = AnalysisReport(
                stats=stats,
                anomalies=anomalies,
                monthly_trends=monthly_trends,
                generated_at=datetime.now(),
                recurring_transactions=recurring_transactions,
                anomaly_evaluation=anomaly_evaluation,
            )
            
            # Log intermediate output
            self.callback_monitor.on_agent_output(
                self.agent_name,
                {
                    "total_spending": stats.total_spending,
                    "categories_analyzed": len(stats.category_totals),
                    "anomalies_detected": len(anomalies),
                    "recurring_detected": len(recurring_transactions),
                    "visualizations_generated": len(visualizations),
                    "anomaly_evaluation_available": anomaly_evaluation is not None,
                }
            )

            # Store results in shared state
            self.state_manager.set("analysis_report", report.dict())
            self.state_manager.set("recurring_transactions", [item.dict() for item in recurring_transactions])
            self.state_manager.set("visualizations", visualizations)
            if anomaly_evaluation is not None:
                self.state_manager.set("anomaly_evaluation", anomaly_evaluation.dict())
            
            # Log completion
            duration = (datetime.now() - start_time).total_seconds()
            self.callback_monitor.on_agent_complete(self.agent_name, duration)
            
            logger.info(f"Analysis complete: {stats.total_spending:.2f} USD-normalized total spending")
            
            return report
        
        except Exception as e:
            # Log error
            self.callback_monitor.on_agent_error(self.agent_name, e)
            logger.error(f"Agent execution failed: {str(e)}")
            raise
    
    def process_from_state(self) -> AnalysisReport:
        """Process transactions from shared state.
        
        Retrieves categorized transactions from state and performs analysis.
        
        Returns:
            AnalysisReport with analysis results
            
        Raises:
            ValueError: If no transactions found in state
        """
        # Retrieve transactions from state
        txn_dicts = self.state_manager.get("categorized_transactions")
        
        if not txn_dicts:
            raise ValueError("No categorized transactions found in state")
        
        # Convert to CategorizedTransaction objects
        transactions = [
            CategorizedTransaction(**txn_dict)
            for txn_dict in txn_dicts
        ]
        
        # Perform analysis
        return self.analyze(transactions)
    
    def process_from_a2a(self) -> AnalysisReport:
        """Process transactions received via A2A protocol.
        
        Receives categorized transactions from another agent via A2A
        and performs analysis.
        
        Returns:
            AnalysisReport with analysis results
            
        Raises:
            ValueError: If no message received or invalid payload
        """
        # Receive message from A2A protocol
        message = self.a2a_handler.receive_message(self.agent_name)
        
        if not message:
            raise ValueError("No message received via A2A protocol")
        
        # Extract transactions from payload
        if message.payload_type != "list":
            raise ValueError(f"Unexpected payload type: {message.payload_type}")
        
        # Convert payload to CategorizedTransaction objects
        transactions = [
            CategorizedTransaction(**txn_dict)
            for txn_dict in message.payload
        ]
        
        # Perform analysis
        return self.analyze(transactions)
