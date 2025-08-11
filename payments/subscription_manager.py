"""Subscription management system with Stripe and PayPal integration."""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional, Tuple, Any
from sqlalchemy.orm import Session
import stripe
from paypalcheckoutsdk.core import PayPalHttpClient, SandboxEnvironment, LiveEnvironment
from paypalcheckoutsdk.orders import OrdersCreateRequest, OrdersCaptureRequest

from config.settings import settings
from database.database import get_db_session
from database.models import User, Subscription, SubscriptionStatus

logger = logging.getLogger(__name__)

# Configure Stripe
stripe.api_key = settings.stripe_secret_key


class SubscriptionManager:
    """Manages user subscriptions and payments."""
    
    def __init__(self):
        """Initialize the subscription manager."""
        self.stripe_configured = bool(settings.stripe_secret_key)
        self.paypal_configured = bool(settings.paypal_client_id and settings.paypal_client_secret)
        
        # Initialize PayPal client
        if self.paypal_configured:
            environment = (
                LiveEnvironment(settings.paypal_client_id, settings.paypal_client_secret)
                if settings.paypal_environment == "live"
                else SandboxEnvironment(settings.paypal_client_id, settings.paypal_client_secret)
            )
            self.paypal_client = PayPalHttpClient(environment)
        else:
            self.paypal_client = None
        
        # Subscription plans
        self.plans = {
            'monthly': {
                'name': 'Monthly Plan',
                'price': settings.monthly_plan_price,
                'duration_days': 30,
                'stripe_price_id': 'price_monthly',  # Replace with actual Stripe price ID
                'paypal_plan_id': 'P-monthly'  # Replace with actual PayPal plan ID
            },
            'quarterly': {
                'name': 'Quarterly Plan',
                'price': settings.quarterly_plan_price,
                'duration_days': 90,
                'stripe_price_id': 'price_quarterly',
                'paypal_plan_id': 'P-quarterly'
            },
            'annual': {
                'name': 'Annual Plan',
                'price': settings.annual_plan_price,
                'duration_days': 365,
                'stripe_price_id': 'price_annual',
                'paypal_plan_id': 'P-annual'
            }
        }
    
    async def create_stripe_checkout_session(
        self, 
        user_id: int, 
        plan_type: str,
        success_url: str,
        cancel_url: str
    ) -> Optional[str]:
        """Create a Stripe checkout session."""
        try:
            if not self.stripe_configured:
                logger.error("Stripe not configured")
                return None
            
            plan = self.plans.get(plan_type)
            if not plan:
                logger.error(f"Invalid plan type: {plan_type}")
                return None
            
            # Create checkout session
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price': plan['stripe_price_id'],
                    'quantity': 1,
                }],
                mode='subscription',
                success_url=success_url,
                cancel_url=cancel_url,
                client_reference_id=str(user_id),
                metadata={
                    'user_id': user_id,
                    'plan_type': plan_type
                }
            )
            
            return session.url
            
        except Exception as e:
            logger.error(f"Error creating Stripe checkout session: {e}")
            return None
    
    async def create_paypal_order(self, user_id: int, plan_type: str) -> Optional[Dict[str, Any]]:
        """Create a PayPal order."""
        try:
            if not self.paypal_configured:
                logger.error("PayPal not configured")
                return None
            
            plan = self.plans.get(plan_type)
            if not plan:
                logger.error(f"Invalid plan type: {plan_type}")
                return None
            
            request = OrdersCreateRequest()
            request.prefer('return=representation')
            request.request_body({
                "intent": "CAPTURE",
                "purchase_units": [{
                    "amount": {
                        "currency_code": "USD",
                        "value": str(plan['price'])
                    },
                    "description": f"MaffFx {plan['name']} Subscription"
                }],
                "application_context": {
                    "brand_name": "MaffFx",
                    "landing_page": "BILLING",
                    "user_action": "PAY_NOW"
                }
            })
            
            response = self.paypal_client.execute(request)
            
            if response.status_code == 201:
                order = response.result
                return {
                    'order_id': order.id,
                    'approval_url': next(
                        link.href for link in order.links 
                        if link.rel == 'approve'
                    )
                }
            else:
                logger.error(f"PayPal order creation failed: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating PayPal order: {e}")
            return None
    
    async def handle_stripe_webhook(self, payload: str, sig_header: str) -> bool:
        """Handle Stripe webhook events."""
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.stripe_webhook_secret
            )
            
            if event['type'] == 'checkout.session.completed':
                session = event['data']['object']
                await self._handle_successful_payment(
                    user_id=int(session['client_reference_id']),
                    plan_type=session['metadata']['plan_type'],
                    payment_method='stripe',
                    payment_id=session['id'],
                    transaction_id=session['payment_intent']
                )
            
            elif event['type'] == 'invoice.payment_succeeded':
                # Handle recurring payment
                invoice = event['data']['object']
                # Implementation for recurring payments
                pass
            
            elif event['type'] == 'customer.subscription.deleted':
                # Handle subscription cancellation
                subscription = event['data']['object']
                await self._handle_subscription_cancellation(subscription['id'])
            
            return True
            
        except Exception as e:
            logger.error(f"Error handling Stripe webhook: {e}")
            return False
    
    async def capture_paypal_order(self, order_id: str, user_id: int, plan_type: str) -> bool:
        """Capture a PayPal order after approval."""
        try:
            request = OrdersCaptureRequest(order_id)
            response = self.paypal_client.execute(request)
            
            if response.status_code == 201:
                order = response.result
                if order.status == 'COMPLETED':
                    await self._handle_successful_payment(
                        user_id=user_id,
                        plan_type=plan_type,
                        payment_method='paypal',
                        payment_id=order.id,
                        transaction_id=order.purchase_units[0].payments.captures[0].id
                    )
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error capturing PayPal order: {e}")
            return False
    
    async def _handle_successful_payment(
        self,
        user_id: int,
        plan_type: str,
        payment_method: str,
        payment_id: str,
        transaction_id: str
    ):
        """Handle successful payment and activate subscription."""
        try:
            db = get_db_session()
            
            # Get user
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.error(f"User {user_id} not found")
                return
            
            # Get plan details
            plan = self.plans.get(plan_type)
            if not plan:
                logger.error(f"Plan {plan_type} not found")
                return
            
            # Calculate subscription dates
            start_date = datetime.now(timezone.utc)
            end_date = start_date + timedelta(days=plan['duration_days'])
            
            # Create subscription record
            subscription = Subscription(
                user_id=user_id,
                plan_type=plan_type,
                amount=plan['price'],
                currency='USD',
                payment_method=payment_method,
                payment_id=payment_id,
                transaction_id=transaction_id,
                status=SubscriptionStatus.ACTIVE,
                start_date=start_date,
                end_date=end_date
            )
            
            db.add(subscription)
            
            # Update user subscription status
            user.subscription_status = SubscriptionStatus.ACTIVE
            user.subscription_end = end_date
            
            # Mark trial as used if this is first subscription
            if not user.trial_used:
                user.trial_used = True
            
            # Set Stripe customer ID if using Stripe
            if payment_method == 'stripe' and not user.stripe_customer_id:
                # Get customer ID from Stripe session/subscription
                pass
            
            db.commit()
            
            logger.info(f"Subscription activated for user {user_id}: {plan_type}")
            
            # Send confirmation message (implement as needed)
            await self._send_subscription_confirmation(user, plan)
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error handling successful payment: {e}")
    
    async def _handle_subscription_cancellation(self, stripe_subscription_id: str):
        """Handle subscription cancellation."""
        try:
            db = get_db_session()
            
            # Find subscription by Stripe ID
            subscription = db.query(Subscription).filter(
                Subscription.payment_id == stripe_subscription_id
            ).first()
            
            if subscription:
                subscription.status = SubscriptionStatus.CANCELLED
                
                # Update user status
                user = subscription.user
                user.subscription_status = SubscriptionStatus.CANCELLED
                
                db.commit()
                
                logger.info(f"Subscription cancelled for user {user.id}")
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error handling subscription cancellation: {e}")
    
    async def _send_subscription_confirmation(self, user: User, plan: Dict[str, Any]):
        """Send subscription confirmation message."""
        try:
            confirmation_message = f"""
🎉 **Subscription Activated!**

Hi {user.first_name or 'Trader'}!

Your **{plan['name']}** subscription is now active!

✅ **What you get:**
• Professional forex signals daily
• Complete technical analysis
• Risk management guidance
• Priority support

💎 **Subscription Details:**
• Plan: {plan['name']}
• Price: ${plan['price']:.2f}
• Duration: {plan['duration_days']} days
• Status: Active

📈 **Next Steps:**
• Watch for our daily signals
• Join our premium group: @MaffFxPremium
• Contact support: @MaffFxSupport

Thank you for choosing MaffFx!

#MaffFx #Subscription #Activated
            """
            
            # Send via bot (implement integration)
            # await bot_instance.application.bot.send_message(
            #     chat_id=user.telegram_id,
            #     text=confirmation_message,
            #     parse_mode='Markdown'
            # )
            
        except Exception as e:
            logger.error(f"Error sending subscription confirmation: {e}")
    
    async def check_subscription_status(self, user_id: int) -> Tuple[bool, Optional[str]]:
        """Check if user has active subscription."""
        try:
            db = get_db_session()
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return False, "User not found"
            
            now = datetime.now(timezone.utc)
            
            # Check if subscription is active and not expired
            if (user.subscription_status == SubscriptionStatus.ACTIVE and 
                user.subscription_end and user.subscription_end > now):
                return True, "Active"
            
            # Check if in trial period
            elif (user.subscription_status == SubscriptionStatus.TRIAL and 
                  user.subscription_end and user.subscription_end > now):
                return True, "Trial"
            
            # Subscription expired
            elif user.subscription_end and user.subscription_end <= now:
                # Update status to expired
                user.subscription_status = SubscriptionStatus.EXPIRED
                db.commit()
                return False, "Expired"
            
            db.close()
            return False, "No active subscription"
            
        except Exception as e:
            logger.error(f"Error checking subscription status: {e}")
            return False, "Error"
    
    async def get_subscription_info(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed subscription information for a user."""
        try:
            db = get_db_session()
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return None
            
            # Get latest subscription
            latest_subscription = db.query(Subscription).filter(
                Subscription.user_id == user_id
            ).order_by(Subscription.created_at.desc()).first()
            
            now = datetime.now(timezone.utc)
            days_remaining = 0
            
            if user.subscription_end:
                days_remaining = max(0, (user.subscription_end - now).days)
            
            info = {
                'user_id': user_id,
                'status': user.subscription_status.value,
                'end_date': user.subscription_end,
                'days_remaining': days_remaining,
                'trial_used': user.trial_used,
                'latest_subscription': None
            }
            
            if latest_subscription:
                info['latest_subscription'] = {
                    'plan_type': latest_subscription.plan_type,
                    'amount': latest_subscription.amount,
                    'payment_method': latest_subscription.payment_method,
                    'start_date': latest_subscription.start_date,
                    'end_date': latest_subscription.end_date,
                    'status': latest_subscription.status.value
                }
            
            db.close()
            return info
            
        except Exception as e:
            logger.error(f"Error getting subscription info: {e}")
            return None
    
    async def cancel_subscription(self, user_id: int) -> bool:
        """Cancel user subscription."""
        try:
            db = get_db_session()
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            # Update user status
            user.subscription_status = SubscriptionStatus.CANCELLED
            
            # Update latest subscription
            latest_subscription = db.query(Subscription).filter(
                Subscription.user_id == user_id,
                Subscription.status == SubscriptionStatus.ACTIVE
            ).order_by(Subscription.created_at.desc()).first()
            
            if latest_subscription:
                latest_subscription.status = SubscriptionStatus.CANCELLED
                
                # Cancel on payment provider side
                if latest_subscription.payment_method == 'stripe':
                    try:
                        stripe.Subscription.delete(latest_subscription.payment_id)
                    except Exception as e:
                        logger.warning(f"Failed to cancel Stripe subscription: {e}")
            
            db.commit()
            db.close()
            
            logger.info(f"Subscription cancelled for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error cancelling subscription: {e}")
            return False
    
    def get_payment_methods(self) -> Dict[str, bool]:
        """Get available payment methods."""
        return {
            'stripe': self.stripe_configured,
            'paypal': self.paypal_configured
        }
    
    def get_plan_info(self, plan_type: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific plan."""
        return self.plans.get(plan_type)
