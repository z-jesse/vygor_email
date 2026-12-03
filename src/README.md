# Email Variables Documentation

### cancel_booking
| Name | Example |
|---|---|
| class_name | Morning Yoga |
| date | Monday January 1, 2025 |
| first_name | John |
| location | Wild Thing Miami |
| rebook_link | https://www.google.com |
| time | 9:00 pm - 10:00 pm (60 min) |

### cancel_membership
| Name | Example |
|---|---|
| first_name | John |
| membership_end_date | January 1, 2025 |
| membership_name | Gold Membership |
| resubscribe_link | https://www.google.com |
| studio_name | Wild Thing |

### confirm_booking
| Name | Example |
|---|---|
| class_description | Class description from the studio |
| class_name | Morning Yoga |
| date | Monday January 1, 2025 |
| first_name | John |
| image_link | https://res.cloudinary.com/drihq534t/image/upload/v1746592584/emoji_smile_wyeiqj.png |
| location | Wild Thing Miami |
| studio_name | Wild Thing |
| time | 9:00 pm - 10:00 pm (60 min) |

### confirm_membership
| Name | Example |
|---|---|
| first_name | John |
| membership_description | Class description from the studio |
| membership_name | Gold Membership |
| renewal_date | January 1, 2025 |
| studio_name | Wild Thing |

### confirm_membership_presale
Sent when a customer pre-purchases a membership that won't be charged until a future start/opening date.

| Name | Example |
|---|---|
| first_name | John |
| studio_name | Wild Thing |
| membership_name | Founding Membership |
| membership_description | Description from the studio (HTML allowed) |

### confirm_payment
| Name | Example |
|---|---|
| item_list | `[{"name": "Default Class Name", "price": "$12.90"},]` |
| price_total | $12.90 |

### credit_expiration
Reminder sent before a customer's unused credits expire.

| Name | Example |
|---|---|
| first_name | John |
| studio_name | Wild Thing |
| credits | 3 Class Credits (count + credit type name, pre-formatted so singular/plural is correct) |
| membership_name | 10-Class Pack |
| expiration_date | December 31, 2026 |

### invite_customer
| Name | Example |
|---|---|
| studio_name | Wild Thing |

### invite_team
| Name | Example |
|---|---|
| invite_link | https://www.google.com |
| studio_name | Wild Thing |

### receive_gift_card
| Name | Example |
|---|---|
| amount | $100.00 |
| code | 7KQ2-XM4P-9TRB-H3WN |
| expires_at | May 1, 2027 (optional) |
| studio_name | Wild Thing |

### reset_email
| Name | Example |
|---|---|
| reset_link | https://www.google.com |

### verify_email
| Name | Example |
|---|---|
| verification_code | 123456 |
