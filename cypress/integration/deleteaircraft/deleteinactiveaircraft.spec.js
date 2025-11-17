context("DeleteInactiveAircraftWithNoRelatedTripsOrExpenses", () => {
  it("Should delete inactive aircraft with no related trips or expenses", () => {
    const { email, password, sub_id, sub_account, username } = Cypress.env();

    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.clickAircraftLink(sub_account);

    cy.get("#inactive-aircraft-collapse").click();

    const firstInactiveAircraftLink = "#inactive-aircraft-table > tbody > tr:nth-child(1) > td:nth-child(1) > a";
    cy.get(firstInactiveAircraftLink).click();

    const AircraftButtons = "#main > div.view-panel > footer > nav";
    cy.get(AircraftButtons)
    .children()
    .its("length")
    .then((childCount) => {
      if (childCount === 2) {
        cy.get("#main > div.view-panel > footer > nav > a.delete.ajax-modal").click();
        cy.get("form.ajax-submit > div.footer > input[type=submit]").click();
        cy.url().should("include", `/${sub_account}/track/aircraft/`);
      }
    });
  });
});
