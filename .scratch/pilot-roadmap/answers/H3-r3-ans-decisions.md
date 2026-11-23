## H3-C
DECISION: (a)
RULE: In the browser client, check the string operands of `??` in an error-code slot the same way as the operands of `||` and `&&`, and name `??` in the requirement sentence for the client.
WHY: A `??` default is a code that users can receive, so the check must cover it; the developer guide already lists `??`, and no current client code fails, so this costs nothing today.
