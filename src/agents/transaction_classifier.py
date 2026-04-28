"""Transaction Classifier Agent (ADK-based).

This agent extracts, validates, and categorizes financial transactions from
CSV and JSON files. It uses Pydantic for validation, MCP tools for categorization,
and integrates with StateManager and CallbackMonitor.

Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4, 2.5
"""

import csv
import json
import logging
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import ValidationError

from src.models.financial_models import (
    Transaction,
    CategorizedTransaction,
    Currency,
    TransactionCategory,
    ErrorDetail,
    ValidationErrorReport,
    DataCleaningPreview,
)
from src.tools.mcp_tools import NLPCategorizationTool, MCPToolError
from src.utils.state_manager import StateManager
from src.utils.callback_monitor import CallbackMonitor


logger = logging.getLogger(__name__)


# Exchange rates for currency normalization (USD per unit)
EXCHANGE_RATES = {
    Currency.USD: 1.0,
    Currency.INR: 0.012,
}

REGION_MERCHANT_CATEGORY_OVERRIDES = {
    "INDIA": {
        TransactionCategory.DINING: ["swiggy", "zomato"],
        TransactionCategory.TRANSPORTATION: ["ola", "uber"],
    },
    "GLOBAL": {
        TransactionCategory.DINING: ["starbucks", "mcdonald", "mcdonalds"],
        TransactionCategory.GROCERIES: ["walmart", "target"],
    },
}

MERCHANT_OVERRIDE_CONFIDENCE = 0.98


class TransactionClassifierAgent:
    """ADK-based agent for transaction classification.
    
    Parses transaction data from files, validates using Pydantic models,
    categorizes using NLP MCP tool, and stores results in shared state.
    
    Attributes:
        state_manager: Shared state manager for storing results
        callback_monitor: Monitor for logging agent lifecycle events
        categorization_tool: MCP tool for transaction categorization
        agent_name: Name identifier for this agent
    """
    
    def __init__(
        self,
        state_manager: StateManager,
        callback_monitor: CallbackMonitor,
        categorization_tool: Optional[NLPCategorizationTool] = None
    ):
        """Initialize the Transaction Classifier Agent.
        
        Args:
            state_manager: StateManager instance for shared state
            callback_monitor: CallbackMonitor for logging
            categorization_tool: Optional NLP categorization tool (creates default if None)
        """
        self.state_manager = state_manager
        self.callback_monitor = callback_monitor
        self.categorization_tool = categorization_tool or NLPCategorizationTool()
        self.agent_name = "TransactionClassifierAgent"
        self._cleaning_preview = DataCleaningPreview()

    def parse_transactions(self, file_path: str) -> List[Dict[str, Any]]:
        """Parse transaction data from CSV or JSON file.
        
        Extracts all transaction records from the file without validation.
        
        Args:
            file_path: Path to the transaction file (CSV or JSON)
            
        Returns:
            List of transaction dictionaries
            
        Raises:
            ValueError: If file format is unsupported or file cannot be read
            
        Requirements: 1.1
        """
        path = Path(file_path)
        
        if not path.exists():
            raise ValueError(f"File not found: {file_path}")
        
        if path.suffix.lower() == '.csv':
            return self._parse_csv(path)
        elif path.suffix.lower() == '.json':
            return self._parse_json(path)
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")
    
    def _normalize_key(self, key: str) -> str:
        return ''.join(char for char in str(key).lower() if char.isalnum())

    def _row_value(self, row: Dict[str, Any], *aliases: str) -> Any:
        normalized = {self._normalize_key(key): value for key, value in row.items()}

        for alias in aliases:
            value = normalized.get(self._normalize_key(alias))
            if value not in (None, ''):
                return value

        return None

    def _row_value_with_source(self, row: Dict[str, Any], *aliases: str) -> tuple[Any, Optional[str]]:
        normalized = {self._normalize_key(key): (key, value) for key, value in row.items()}

        for alias in aliases:
            match = normalized.get(self._normalize_key(alias))
            if match and match[1] not in (None, ''):
                return match[1], match[0]

        return None, None

    def _remember_column_mapping(self, source: Optional[str], target: str) -> None:
        if source and source not in self._cleaning_preview.mapped_columns:
            self._cleaning_preview.mapped_columns[source] = target

    def _normalize_currency_value(self, value: Any) -> str:
        if value is None:
            return Currency.USD.value

        currency = str(value).strip().upper()
        if currency in {'$', 'DOLLAR', 'DOLLARS', 'USD ($)'}:
            return Currency.USD.value
        if currency in {'₹', 'RS', 'RUPEE', 'RUPEES', 'INR (₹)'}:
            return Currency.INR.value
        return currency

    def _parse_amount_value(self, value: Any) -> Any:
        if isinstance(value, (int, float)):
            return float(value)
        if value is None:
            return value

        cleaned = str(value).strip()
        for token in ['$', '₹', 'USD', 'INR', ',']:
            cleaned = cleaned.replace(token, '')
        cleaned = cleaned.strip()

        try:
            return float(cleaned)
        except (ValueError, TypeError):
            return value

    def _parse_date_value(self, value: Any) -> Any:
        if not isinstance(value, str):
            return value

        try:
            return datetime.fromisoformat(value.strip())
        except (ValueError, TypeError):
            return value

    def _parse_boolean_flag(self, value: Any) -> Optional[bool]:
        if value in (None, ''):
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(int(value))

        normalized = str(value).strip().lower()
        if normalized in {'1', 'true', 'yes', 'y'}:
            return True
        if normalized in {'0', 'false', 'no', 'n'}:
            return False
        return None

    def _category_from_hint(self, *values: Any) -> Optional[TransactionCategory]:
        text = ' '.join(str(value).lower() for value in values if value not in (None, '')).strip()
        if not text:
            return None

        normalized_parts = [part.strip() for part in re.split(r'[^a-z0-9]+', text) if part.strip()]
        normalized_text = ' '.join(normalized_parts)
        alias_map = {
            'food': TransactionCategory.DINING,
            'travel': TransactionCategory.TRANSPORTATION,
            'transport': TransactionCategory.TRANSPORTATION,
            'bills': TransactionCategory.UTILITIES,
            'fun': TransactionCategory.ENTERTAINMENT,
            'medical': TransactionCategory.HEALTHCARE,
        }
        if normalized_text in alias_map:
            return alias_map[normalized_text]

        for part in normalized_parts:
            if part in alias_map:
                return alias_map[part]

        raw_compact = ''.join(normalized_parts)
        compact_alias_map = {
            'foodanddrink': TransactionCategory.DINING,
            'transportation': TransactionCategory.TRANSPORTATION,
        }
        if raw_compact in compact_alias_map:
            return compact_alias_map[raw_compact]

        text = normalized_text

        if not text:
            return None

        text = ' '.join(str(value).lower() for value in values if value not in (None, '')).strip()
        if not text:
            return None

        mappings = [
            (TransactionCategory.DINING, ['restaurant', 'restaurants', 'dining', 'swiggy', 'zomato', 'cafe', 'coffee', 'biryani', 'pizza']),
            (TransactionCategory.GROCERIES, ['grocery', 'groceries', 'supermarket', 'food store', 'market']),
            (TransactionCategory.TRANSPORTATION, ['transport', 'transportation', 'gas', 'fuel', 'uber', 'taxi', 'metro', 'ola', 'ride']),
            (TransactionCategory.HOUSING, ['rent', 'mortgage', 'housing', 'apartment', 'lease']),
            (TransactionCategory.UTILITIES, ['utility', 'utilities', 'electricity', 'water', 'internet', 'mobile', 'phone', 'bill']),
            (TransactionCategory.ENTERTAINMENT, ['entertainment', 'netflix', 'spotify', 'prime', 'music', 'movie', 'cinema', 'youtube']),
            (TransactionCategory.HEALTHCARE, ['health', 'healthcare', 'doctor', 'hospital', 'pharmacy', 'medical']),
            (TransactionCategory.SHOPPING, ['shopping', 'amazon', 'flipkart', 'store', 'mall']),
            (TransactionCategory.INCOME, ['income', 'salary', 'paycheck', 'deposit', 'credit']),
        ]

        for category in TransactionCategory:
            if category.value.lower() == text:
                return category

        for category, keywords in mappings:
            if any(keyword in text for keyword in keywords):
                return category

        return None

    def _normalize_transaction_row(self, row: Dict[str, Any], index: int) -> Dict[str, Any]:
        transaction_id, id_source = self._row_value_with_source(
            row,
            'id',
            'transaction_id',
            'transaction id',
            'txn_id',
            'txn id'
        )
        if transaction_id is None:
            transaction_id = f"txn_{index + 1:06d}"
            self._cleaning_preview.generated_ids += 1
        self._remember_column_mapping(id_source, 'id')

        date, date_source = self._row_value_with_source(row, 'date', 'transaction_date', 'transaction date', 'posted_date', 'posted date')
        description, description_source = self._row_value_with_source(row, 'description', 'desc', 'merchant', 'payee', 'narration', 'details')
        amount, amount_source = self._row_value_with_source(row, 'amount', 'transaction_amount', 'transaction amount')
        currency, currency_source = self._row_value_with_source(row, 'currency')
        category_hint, category_source = self._row_value_with_source(row, 'category_normalized', 'category normalized', 'category', 'source_category')
        transaction_type, type_source = self._row_value_with_source(row, 'transaction type', 'transaction_type', 'type')
        account_name, account_source = self._row_value_with_source(row, 'account name', 'account_name', 'account')
        is_anomaly, anomaly_source = self._row_value_with_source(row, 'is_anomaly', 'anomaly', 'anomaly_flag', 'is anomaly')
        is_anomaly_ground_truth = self._parse_boolean_flag(is_anomaly)

        if category_hint is None:
            category_hint = self._row_value(row, 'category_label', 'category label')
            if category_hint is not None and category_source is None:
                category_source = 'category_label'

        if category_hint is None:
            category_hint = self._row_value(row, 'merchant_category', 'merchant category')
            if category_hint is not None and category_source is None:
                category_source = 'merchant_category'

        if transaction_type and category_hint is None:
            category_hint = transaction_type

        if amount is None:
            amount_usd, amount_usd_source = self._row_value_with_source(row, 'amount_usd', 'amount usd', 'usd amount', 'amount in usd')
            amount_inr, amount_inr_source = self._row_value_with_source(row, 'amount_inr', 'amount inr', 'inr amount', 'amount in inr')

            if amount_usd is not None:
                amount = amount_usd
                amount_source = amount_usd_source
                currency = currency or Currency.USD.value
            elif amount_inr is not None:
                amount = amount_inr
                amount_source = amount_inr_source
                currency = currency or Currency.INR.value

        merchant, merchant_source = self._row_value_with_source(row, 'merchant', 'merchant_name', 'merchant name', 'payee')
        merchant = merchant or description
        if description is None and merchant is not None:
            description = merchant
        source_category = self._category_from_hint(category_hint, description, merchant, transaction_type)

        self._remember_column_mapping(date_source, 'date')
        self._remember_column_mapping(description_source, 'description')
        self._remember_column_mapping(amount_source, 'amount')
        self._remember_column_mapping(currency_source, 'currency')
        self._remember_column_mapping(merchant_source, 'merchant')
        self._remember_column_mapping(category_source, 'source_category')
        self._remember_column_mapping(type_source, 'transaction_type')
        self._remember_column_mapping(account_source, 'account_name')
        self._remember_column_mapping(anomaly_source, 'is_anomaly_ground_truth')
        if amount_source:
            self._cleaning_preview.selected_amount_sources[amount_source] = self._cleaning_preview.selected_amount_sources.get(amount_source, 0) + 1
        if source_category:
            self._cleaning_preview.category_hint_rows += 1

        return {
            'id': str(transaction_id),
            'date': self._parse_date_value(date),
            'description': str(description) if description is not None else description,
            'amount': self._parse_amount_value(amount),
            'currency': self._normalize_currency_value(currency),
            'merchant': str(merchant) if merchant is not None else merchant,
            'is_anomaly_ground_truth': is_anomaly_ground_truth,
            '_source_category': source_category,
            '_source_category_text': str(category_hint) if category_hint is not None else None,
            '_transaction_type': str(transaction_type) if transaction_type is not None else None,
            '_account_name': str(account_name) if account_name is not None else None,
        }

    def _parse_csv(self, path: Path) -> List[Dict[str, Any]]:
        """Parse transactions from CSV file.

        Args:
            path: Path to CSV file

        Returns:
            List of transaction dictionaries
        """
        transactions = []

        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for index, row in enumerate(reader):
                transactions.append(self._normalize_transaction_row(row, index))

        self._cleaning_preview.total_rows = len(transactions)
        self._cleaning_preview.parsed_rows = len(transactions)
        return transactions

    def _parse_json(self, path: Path) -> List[Dict[str, Any]]:
        """Parse transactions from JSON file.

        Args:
            path: Path to JSON file

        Returns:
            List of transaction dictionaries
        """
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Handle both array of transactions and object with transactions key
        if isinstance(data, list):
            transactions = data
        elif isinstance(data, dict) and 'transactions' in data:
            transactions = data['transactions']
        else:
            raise ValueError("JSON must be an array or object with 'transactions' key")

        normalized_transactions = [
            self._normalize_transaction_row(transaction, index)
            for index, transaction in enumerate(transactions)
        ]
        self._cleaning_preview.total_rows = len(normalized_transactions)
        self._cleaning_preview.parsed_rows = len(normalized_transactions)
        return normalized_transactions

    def validate_transaction(self, transaction: Dict[str, Any]) -> Transaction:
        """Validate a transaction dictionary against Pydantic schema.
        
        Args:
            transaction: Transaction dictionary to validate
            
        Returns:
            Validated Transaction object
            
        Raises:
            ValidationError: If validation fails
            
        Requirements: 1.2
        """
        return Transaction(**transaction)
    
    def normalize_currency(self, amount: float, currency: Currency) -> float:
        """Normalize USD/INR currency amount to USD.

        Converts transaction amounts from USD or INR to USD
        using predefined exchange rates (USD per unit).

        Args:
            amount: Transaction amount in original currency
            currency: Currency type

        Returns:
            Amount normalized to USD

        Requirements: 1.5
        """
        if currency not in EXCHANGE_RATES:
            logger.warning(f"Unknown currency {currency}, using 1:1 rate")
            return amount

        return amount * EXCHANGE_RATES[currency]

    def _detect_region_from_currency(self, currency: Currency) -> str:
        return "INDIA" if currency == Currency.INR else "GLOBAL"

    def _merchant_override_match(
        self,
        merchant: Optional[str],
        description: str,
        currency: Currency,
    ) -> Optional[Dict[str, Any]]:
        region = self._detect_region_from_currency(currency)
        merchant_text = str(merchant or "").strip().lower()
        description_text = str(description or "").strip().lower()
        searchable_text = " ".join(part for part in [merchant_text, description_text] if part).strip()

        if not searchable_text:
            return None

        for category, merchant_keywords in REGION_MERCHANT_CATEGORY_OVERRIDES.get(region, {}).items():
            for keyword in merchant_keywords:
                if re.search(rf"\b{re.escape(keyword)}\b", searchable_text):
                    return {
                        "normalized_category": category,
                        "confidence_score": MERCHANT_OVERRIDE_CONFIDENCE,
                    }

        return None

    def _conservative_category_fallback(self, transaction: Transaction) -> Optional[TransactionCategory]:
        return self._category_from_hint(
            transaction.description,
            transaction.merchant,
        )

    def categorize_transaction(
        self,
        transaction: Transaction,
        source_category: Optional[TransactionCategory] = None
    ) -> CategorizedTransaction:
        """Categorize a transaction using NLP MCP tool.
        
        Assigns a category and confidence score to the transaction
        based on its description.
        
        Args:
            transaction: Validated transaction to categorize
            
        Returns:
            CategorizedTransaction with category and confidence
            
        Raises:
            MCPToolError: If categorization fails
            
        Requirements: 2.1, 2.2, 2.3, 2.4
        """
        if source_category:
            category = source_category
            confidence_score = 0.95
        else:
            merchant_override = self._merchant_override_match(
                transaction.merchant,
                transaction.description,
                transaction.currency,
            )
            if merchant_override:
                category = merchant_override['normalized_category']
                confidence_score = merchant_override['confidence_score']
            else:
                try:
                    result = self.categorization_tool.execute(description=transaction.description)
                    category = result['category']
                    confidence_score = result['confidence_score']
                    if category == TransactionCategory.UNCATEGORIZED:
                        fallback_category = self._conservative_category_fallback(transaction)
                        if fallback_category is not None:
                            category = fallback_category
                            confidence_score = max(confidence_score, 0.55)
                except MCPToolError as e:
                    logger.warning(f"Categorization failed for transaction {transaction.id}: {str(e)}")
                    fallback_category = self._conservative_category_fallback(transaction)
                    if fallback_category is not None:
                        category = fallback_category
                        confidence_score = 0.55
                    else:
                        category = TransactionCategory.UNCATEGORIZED
                        confidence_score = 0.0
        
        # Normalize currency
        normalized_amount_usd = self.normalize_currency(
            transaction.amount,
            transaction.currency
        )
        
        # Create categorized transaction
        return CategorizedTransaction(
            id=transaction.id,
            date=transaction.date,
            description=transaction.description,
            amount=transaction.amount,
            currency=transaction.currency,
            merchant=transaction.merchant,
            is_anomaly_ground_truth=transaction.is_anomaly_ground_truth,
            category=category,
            confidence_score=confidence_score,
            normalized_amount_usd=normalized_amount_usd,
        )
    
    def process_all(self, file_path: str) -> List[CategorizedTransaction]:
        """Process all transactions from a file.
        
        Orchestrates the complete transaction processing pipeline:
        1. Parse transactions from file
        2. Validate each transaction
        3. Categorize each transaction
        4. Store results in shared state
        
        Args:
            file_path: Path to transaction file
            
        Returns:
            List of categorized transactions
            
        Raises:
            ValueError: If file cannot be processed
            
        Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4, 2.5
        """
        start_time = datetime.now()
        
        # Log agent start
        self.callback_monitor.on_agent_start(
            self.agent_name,
            {"file_path": file_path}
        )
        
        try:
            # Parse transactions
            logger.info(f"Parsing transactions from {file_path}")
            raw_transactions = self.parse_transactions(file_path)
            logger.info(f"Parsed {len(raw_transactions)} transactions")
            
            # Validate and categorize transactions
            categorized_transactions = []
            validation_errors = []
            
            for i, raw_txn in enumerate(raw_transactions):
                try:
                    source_category = raw_txn.pop('_source_category', None)
                    raw_txn.pop('_source_category_text', None)
                    raw_txn.pop('_transaction_type', None)
                    raw_txn.pop('_account_name', None)

                    # Validate transaction
                    validated_txn = self.validate_transaction(raw_txn)

                    # Categorize transaction
                    categorized_txn = self.categorize_transaction(validated_txn, source_category)
                    categorized_transactions.append(categorized_txn)
                    
                except ValidationError as e:
                    # Log validation error
                    error_detail = ErrorDetail(
                        error_type="ValidationError",
                        message=str(e),
                        timestamp=datetime.now(),
                        context={"transaction_index": i, "transaction_data": raw_txn}
                    )
                    validation_errors.append(error_detail)
                    if len(self._cleaning_preview.validation_examples) < 3:
                        self._cleaning_preview.validation_examples.append(str(e))
                    logger.warning(f"Validation failed for transaction {i}: {str(e)}")
                
                except Exception as e:
                    # Log other errors
                    error_detail = ErrorDetail(
                        error_type=type(e).__name__,
                        message=str(e),
                        timestamp=datetime.now(),
                        context={"transaction_index": i, "transaction_data": raw_txn}
                    )
                    validation_errors.append(error_detail)
                    if len(self._cleaning_preview.validation_examples) < 3:
                        self._cleaning_preview.validation_examples.append(str(e))
                    logger.error(f"Error processing transaction {i}: {str(e)}")
            
            # Log intermediate output
            self.callback_monitor.on_agent_output(
                self.agent_name,
                {
                    "total_parsed": len(raw_transactions),
                    "successfully_categorized": len(categorized_transactions),
                    "validation_errors": len(validation_errors)
                }
            )
            
            # Store results in shared state
            self.state_manager.set(
                "categorized_transactions",
                [txn.dict() for txn in categorized_transactions]
            )
            self._cleaning_preview.valid_rows = len(categorized_transactions)
            self._cleaning_preview.failed_rows = len(validation_errors)
            self.state_manager.set("data_cleaning_preview", self._cleaning_preview.dict())

            # Store validation errors if any
            if validation_errors:
                error_report = ValidationErrorReport(
                    total_errors=len(validation_errors),
                    errors=validation_errors,
                    failed_records=[e.context.get("transaction_data", {}) for e in validation_errors]
                )
                self.state_manager.set("validation_errors", error_report.dict())
            
            # Log completion
            duration = (datetime.now() - start_time).total_seconds()
            self.callback_monitor.on_agent_complete(self.agent_name, duration)
            
            logger.info(
                f"Processing complete: {len(categorized_transactions)} transactions categorized, "
                f"{len(validation_errors)} errors"
            )
            
            return categorized_transactions
        
        except Exception as e:
            # Log error
            self.callback_monitor.on_agent_error(self.agent_name, e)
            logger.error(f"Agent execution failed: {str(e)}")
            raise
