from datetime import datetime
from optparse import make_option

from django.contrib.contenttypes.models import ContentType
from django.core.management.base import NoArgsCommand

from aviation.apps.client.models import ClientProfile
from aviation.apps.expenses.utils import ExpenseInfo
from aviation.apps.flag.models import Flag
from aviation.apps.financial import models as financial_models
from aviation.apps.location.models import Location


class Command(NoArgsCommand):
    help = "Find tranactions that are flagged with "
    "Airport code missing...InFlight[] and replace with the 'InFlight' "
    "special Location"

    option_list = NoArgsCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
        make_option(
            '--verbose', action='store_true',
            help="Display debug information"),
        make_option(
            '--cleared_by', action='store',
            help="Specify a User id to use on the Flag.cleared_by"),
    )

    def handle_noargs(self, save, verbose, cleared_by, **options):
        try:
            self.set_inflight_location(save, verbose, cleared_by)
        except Exception:
            raise

    def set_inflight_location(self, save, verbose, cleared_by):
        inflight_missing_flags = Flag.objects.filter(
            title="ESS migration: Airport code missing "
            "in ess location 'InFlight []'",
            content_type=ContentType.objects.get_for_model(
                financial_models.Transaction))

        if cleared_by:
            try:
                clearing_user = ClientProfile.objects.get(pk=cleared_by)
                self.stdout.write("<{}> will be set as the `cleared_by` user"
                                  .format(clearing_user))
            except ClientProfile.DoesNotExist:
                self.stdout.write("No profile matches id: {}. "
                                  "No transactions will be converted"
                                  .format(cleared_by))
                return

        if inflight_missing_flags:
            missing_locations = []
            for flag in inflight_missing_flags:
                if not flag.content_object.location:
                    missing_locations.append(flag)
                    if verbose:
                        self.stdout.write("<{0.pk}> {0} "
                                          "flagged missing InFlight"
                                          .format(flag.content_object))

            self.stdout.write("Found {} Transaction flagged "
                              "with InFlight location missing"
                              .format(len(missing_locations)))

            cleared_flags = 0
            updated_locations = 0

            if save:
                inflight_location = Location.objects.get(main_code="INFLIGHT")
                for flag in missing_locations:
                    transaction = flag.content_object
                    transaction.location = inflight_location
                    transaction.save()
                    # Also should set location on lineitems.
                    lineitems = ExpenseInfo(transaction)\
                        .get_displayable_lineitems()
                    for lineitem in lineitems:
                        lineitem.location = inflight_location
                        lineitem.save()
                    if verbose:
                        # Show the changed transaction.
                        self.stdout.write('<{}> {}  new location {}\n'
                                          .format(transaction.pk, transaction,
                                                  inflight_location))
                    updated_locations += 1

                    if not flag.cleared:
                        flag.cleared = True
                        if cleared_by:
                            flag.cleared_by = clearing_user
                        # force a datetime update
                        flag.date_cleared = datetime.now()
                        flag.save()
                        if verbose:
                            self.stdout.write("Flag <{}> cleared\n"
                                              .format(flag.id))
                        cleared_flags += 1

            self.stdout.write("Updated {0} Transactions and removed {1} flags"
                              .format(updated_locations, cleared_flags))
        else:
            self.stdout.write("No transactions found with 'In Flight' "
                              "missing flag")
