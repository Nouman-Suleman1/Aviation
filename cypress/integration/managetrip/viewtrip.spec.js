/// <reference types="cypress" />
import "../../support/commands";


context("ViewTrips", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#primary-nav > div > a.aircraft")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/track/aircraft/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createAircraft();

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createTrip();

    cy.get("#primary-nav > div > a.inbox")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/dashboard/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.wait(2000);

    cy.get("#top-nav-right > a.sign-out")
      .click();
  });

  it("Trip list sort order", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#trip-index > header > div > a").click();

    cy.fixture("trip").then((tripInfo) => {
      cy.get("#id_title")
        .type(tripInfo.name, { delay: 30 });

      cy.get("#id_description")
        .type(tripInfo.description, { delay: 30 });

      cy.get('input.pilot-autocomplete').clear()
        .type(tripInfo.pilot, { delay: 30 }).first().click();

      cy.wait(1000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get('input.passenger-autocomplete').clear()
        .type(tripInfo.passenger, { delay: 30 });

      cy.wait(1000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get(".end_location").type(tripInfo.endLocation, { delay: 30, force: true });

      cy.wait(2000);

      cy.get("ul.ui-autocomplete li").first().click({ force: true });

      cy.get('select.asset_used')
        .find('option')
        .contains('Aircraft')
        .next()
        .invoke('val')
        .then((nextOptionValue) => {
          cy.get('select.asset_used').select(nextOptionValue);
        });

      cy.get("select.invoicee").first().select(tripInfo.leasedBy);

      cy.get("input.start_date").type(Cypress.moment().format("YYYY-MM-DD"));

      cy.get("input.end_date").type(Cypress.moment().add(1, "day").format("YYYY-MM-DD"))

      cy.get("input.engine_hours").type(tripInfo.hours, { delay: 30 });

      cy.get(".start_location").type(tripInfo.startLocation, { delay: 30, force: true });

      cy.wait(2000);

      cy.get("ul.ui-autocomplete li").first().click({ force: true });

      cy.get("input.fuel_burned").type(tripInfo.galons, { delay: 30 });

      cy.get("input.distance").type(tripInfo.nauticalMiles, { delay: 30 });
    });

    cy.get("#save-trip-button-bottom").click();

    cy.wait(2000);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get('.trip.list-item').then(trips => {
      let tripList = trips.map((index, trip) => {
        let startDate = Cypress.$(trip).find('.line-item-value:contains("Start Date")').next().text();
        let tripCode = Cypress.$(trip).find('.list-item-status-value.trip-code-value').text();
        return { startDate, tripCode };
      }).get();

      let sortedTripList = [...tripList].sort((a, b) => {
        let dateComparison = new Date(b.startDate) - new Date(a.startDate);
        return dateComparison !== 0 ? dateComparison : a.tripCode.localeCompare(b.tripCode);
      });
      expect(tripList).to.deep.equal(sortedTripList);
    });
  });

  it("Filter trips by date ranges", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", "awarnys-aviation")
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });
    
    cy.createTrip();

    cy.get("#primary-nav > div > a.trips")
    .should("have.attr", "href")
    .and("include", `/${Cypress.env("sub_account")}/trip/`)
    .then((href) => {
      cy.visit(href);
    });

    const start = Cypress.moment().startOf("month").startOf("day");
    const end = Cypress.moment().endOf("month").endOf("day");

    cy.get("#id_trip_date_range_start")
      .type(start.format("YYYY-MM-DD"), {
        delay: 30,
        force: true
      })
      .blur();

    cy.get("#id_trip_date_range_end")
      .type(end.format("YYYY-MM-DD"), {
        delay: 30,
        force: true
      })
      .blur();

    cy.wait(2000);

    cy.get(
      "div.table-wrapper > div.list-item > a > div.trip-list-items > div.list-item-section:nth-child(1) > div.line-item > div.line-item-value"
    ).each(($el) => {
      var date = $el.text();
      assert(
        Cypress.moment(date).isBetween(start, end, "seconds"),
        "Date range is between start and end"
      );
    });
  });

  it("Filter trips by description", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button").click();

    cy.fixture("trip").then((tripInfo) => {
      cy.get("#id_description").type(tripInfo.description, {
        delay: 30,
        force: true
      }).blur();

      cy.wait(2000);

      cy.get('.table-wrapper .trip.list-item')
        .should('have.length.greaterThan', 0);

      cy.get('.table-wrapper .trip.list-item')
        .first().click();

      cy.get('.trip-description')
        .contains(tripInfo.description);
    });
  });

  it("Filter trips by invoice", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button").click();

    cy.get('input[name="description"]').should("be.visible");

    cy.get("#id_pilot_chosen").should("be.visible");

    cy.get("#id_passenger_chosen").should("be.visible")

    cy.fixture("trip").then((tripInfo) => {
      cy.get(`select#id_invoicee option:contains(${tripInfo.leasedBy}):first`).then($option => {
        cy.get('select#id_invoicee').select($option.val());
      });

      cy.wait(1000);

      cy.get('select#id_invoicee option:selected').should('have.text', tripInfo.leasedBy);

      cy.get('.table-wrapper .trip.list-item').should('have.length.greaterThan', 0);

      cy.wait(1000);

      cy.get('.table-wrapper .trip.list-item').first().click();

      cy.wait(2000);

      cy.get('.meta.table-wrapper')
        .contains('th', 'Lessees')
        .next()
        .should('contain', tripInfo.leasedBy);
    })
  });

  it("Filter trips by active aircraft", () => {

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button").click();

    cy.get(".extra-filter-field .clear")
      .click()

    cy.get("div#id_aircraft_chosen > ul > li").first().click();
    cy.wait(500);

    cy.fixture("trip").then((tripInfo) => {
      cy.contains('.chosen-results li', tripInfo.aircraft)
        .first().click();

      cy.wait(2000);

      cy.get('.table-wrapper .trip.list-item')
        .should('have.length.greaterThan', 0);

      cy.get('.table-wrapper .trip.list-item')
        .each(($trip) => {
          let aircraft = $trip.find('.line-item-value').eq(2);
          expect(aircraft.text()).to.include(tripInfo.aircraft);
        });
    });
  });

  it("Filter trips by location", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.fixture("trip").then((tripInfo) => {
      cy.get("#location-autocomplete").type(tripInfo.startLocation, { delay: 30, force: true });

      cy.wait(1000);

      cy.get('.ui-autocomplete').should('be.visible');

      cy.get("ul.ui-autocomplete li").first().click();

      cy.wait(2000);

      cy.get('.table-wrapper .trip.list-item').should('have.length.greaterThan', 0);

      cy.get('.table-wrapper .trip.list-item').first().click();

      cy.wait(1000);

      cy.get('section.legs').click();

      cy.get('div.leg').first().find('div.content').contains(tripInfo.startLocation).should('exist');
    })
  });

  it("Summary Fields", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    //
    cy.get(
      "div.table-wrapper > div.trip.list-item > a > div.list-item-code > div.list-item-status-value.trip-code-value"
    ).each(($el) => {
      cy.wrap($el)
        .invoke("text")
        .then((value) => {
          assert.isAbove(value.length, 0, "Trip Value Exists");
        });
    });

    cy.get(
      "div.table-wrapper > div.trip.list-item > a > div.list-items.trip-list-items > div.list-item-section > div.line-item > div.line-item-value"
    ).each(($el) => {
      cy.wrap($el)
        .invoke("text")
        .then((value) => {
          assert.isAbove(value.length, 0, "Values exists");
        });
    });
  });

  it("Filter trips by pilot", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button")
      .click();

    cy.get('input[name="description"]')
      .should("be.visible");

    cy.get("#id_pilot_chosen")
      .should("be.visible");

    cy.get("#id_passenger_chosen")
      .should("be.visible")

    cy.get(".extra-filter-field .clear")
      .click()

    cy.get('#id_pilot_chosen .chosen-choices input')
      .click();

    cy.get('#id_pilot_chosen')
      .should('have.class', 'chosen-container-active');

    cy.fixture("trip").then((tripInfo) => {
      cy.get('.chosen-results li')
        .contains(tripInfo.pilot)
        .click();

      cy.get('#id_pilot_chosen .chosen-choices span')
        .should('contain', tripInfo.pilot)

      cy.get('.table-wrapper .trip.list-item')
        .should('have.length.greaterThan', 0);
    });
  });

  it("Filter trips by passengers", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button")
      .click();

    cy.get('input[name="description"]')
      .should("be.visible");

    cy.get("#id_pilot_chosen")
      .should("be.visible");

    cy.get("#id_passenger_chosen")
      .should("be.visible")

    cy.get(".extra-filter-field .clear")
      .click()

    cy.get('#id_passenger_chosen .chosen-choices input')
      .click();

    cy.get('#id_passenger_chosen')
      .should('have.class', 'chosen-container-active');

    cy.fixture("trip").then((tripInfo) => {
      cy.get('.chosen-results li')
        .contains(tripInfo.passenger)
        .click();

      cy.get('#id_passenger_chosen .chosen-choices span')
        .should('contain', tripInfo.passenger)

      cy.get('.table-wrapper .trip.list-item')
        .should('have.length.greaterThan', 0);
    });
  });

  it("Filter trips by field with missing data", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button")
      .click();

    cy.get('input[name="description"]')
      .should("be.visible");

    cy.get("#id_pilot_chosen")
      .should("be.visible");

    cy.get("#id_passenger_chosen")
      .should("be.visible")

    cy.get(".extra-filter-field .clear")
      .click()

    cy.get("#trip-index > header > div > a")
      .click();

    cy.fixture("trip").then((tripInfo) => {
      cy.get("#id_title")
        .type(tripInfo.name, { delay: 30 });

      cy.get("#id_description")
        .type(tripInfo.description, { delay: 30 });

      cy.get('input.pilot-autocomplete').clear()
        .type(tripInfo.pilot, { delay: 30 }).first().click();

      cy.wait(1000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.wait(1000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get(".end_location").type(tripInfo.endLocation, { delay: 30, force: true });

      cy.wait(2000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get('select.asset_used')
        .find('option')
        .contains('Aircraft')
        .next()
        .invoke('val')
        .then((nextOptionValue) => {
          cy.get('select.asset_used').select(nextOptionValue);
        });

      cy.get("select.invoicee")
        .first().select(tripInfo.leasedBy);

      cy.get("input.start_date")
        .type(Cypress.moment().format("YYYY-MM-DD"))

      cy.get("input.end_date")
        .type(Cypress.moment().add(1, "day").format("YYYY-MM-DD"))

      cy.get("input.engine_hours")
        .type(tripInfo.hours, { delay: 30 });

      cy.get(".start_location")
        .type(tripInfo.startLocation, { delay: 30, force: true });

      cy.wait(2000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get("input.fuel_burned")
        .type(tripInfo.galons, { delay: 30 });

      cy.get("input.distance")
        .type(tripInfo.nauticalMiles, { delay: 30 });
    });

    cy.get("#save-trip-button-bottom")
      .click();

    cy.wait(2000);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#advanced-filter-button")
      .click();

    cy.get('#id_missing_chosen .chosen-choices input')
      .click({ force: true });

    cy.get('#id_missing_chosen')
      .should('have.class', 'chosen-container-active');

    cy.get('.chosen-results li')
      .contains("Aircraft").click();

    cy.get('#id_missing_chosen .chosen-choices span')
      .should('contain', "Aircraft")

    cy.get('.table-wrapper h3')
      .should("have.text", "Your search returned no results.");

    cy.get(".search-choice-close")
      .click()

    cy.wait(1000);

    cy.get('.chosen-results li')
      .contains("Passengers").click({ force: true });
    
    cy.get('#id_missing_chosen .chosen-choices span')
      .should('contain', "Passengers")

    cy.get('.table-wrapper .trip.list-item')
      .should('have.length.greaterThan', 0);

    cy.get('.table-wrapper .trip.list-item')
      .first().click();

    cy.wait(1000);

    cy.get('.meta.table-wrapper')
      .contains('th', 'Passengers')
      .next()
      .should('contain', "None");
  })
});