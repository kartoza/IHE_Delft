import logging

from django.contrib import messages
from geonode.people.adapters import LocalAccountAdapter

logger = logging.getLogger(__name__)


class DelftAccountAdapter(LocalAccountAdapter):
    """Account adapter of GeoNode that can send email without a request."""

    def send_mail(self, template_prefix, email, context):
        enh_context = self.enhanced_invitation_context(context)
        msg = self.render_mail(template_prefix, email, enh_context)
        try:
            msg.send()
        except Exception as e:
            logger.exception(e)
            request = context.get("request")
            if request is not None:
                messages.warning(
                    request,
                    f"An error occurred while trying to send the email: {e}"
                )
